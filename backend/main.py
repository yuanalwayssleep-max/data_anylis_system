import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import URL, create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

logger = logging.getLogger(__name__)
DB_KEYS = ('DB_HOST', 'DB_PORT', 'DB_NAME', 'DB_USER', 'DB_PASSWORD')


class ConfigurationError(ValueError):
    pass


def build_engine() -> Engine:
    load_dotenv()
    missing = [key for key in DB_KEYS if not os.getenv(key, '').strip()]
    if missing:
        raise ConfigurationError('缺少必填环境变量：' + '、'.join(missing))

    port = os.environ['DB_PORT'].strip()
    if not (port.isascii() and port.isdecimal() and len(port) <= 5 and 1 <= int(port) <= 65535):
        raise ConfigurationError('DB_PORT 必须是 1 到 65535 之间的整数')

    url = URL.create(
        'postgresql+psycopg',
        os.environ['DB_USER'],
        os.environ['DB_PASSWORD'],
        host=os.environ['DB_HOST'].strip(),
        port=int(port),
        database=os.environ['DB_NAME'],
    )
    return create_engine(
        url,
        poolclass=NullPool,
        connect_args={
            'connect_timeout': 3,
            'options': '-c statement_timeout=3000 -c default_transaction_read_only=on',
        },
    )


def check_database(engine: Engine) -> str | None:
    try:
        with engine.connect() as connection:
            if connection.execute(text('SELECT 1')).scalar_one() != 1:
                return '数据库健康检查结果异常'
    except OperationalError:
        return '数据库连接失败或查询超时'
    except Exception:
        return '数据库健康检查执行失败'
    return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = None
    try:
        try:
            engine = build_engine()
            reason = check_database(engine)
        except ConfigurationError as exc:
            reason = str(exc)
        except Exception:
            reason = '数据库引擎初始化失败'

        if reason:
            message = f'服务启动失败：{reason}'
            logger.error(message)
            raise RuntimeError(message)

        app.state.engine = engine
        yield
    finally:
        if engine is not None:
            engine.dispose()


app = FastAPI(lifespan=lifespan)


@app.get('/api/health')
def health(request: Request):
    reason = check_database(request.app.state.engine)
    if reason:
        return JSONResponse(
            status_code=503,
            content={'status': 'error', 'database': 'disconnected', 'reason': reason},
        )
    return {'status': 'ok', 'database': 'connected'}

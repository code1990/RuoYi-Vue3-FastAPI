import sqlite3
from pathlib import Path


class FutureKdjSignalDao:
    TABLE = 't_future_period_kdj_signal'

    @classmethod
    def get_signals(cls, database_path: str, contract_code: str, trade_date: str | None) -> dict:
        path = Path(database_path)
        if not path.is_file():
            return {'contractCode': contract_code, 'tradeDate': trade_date, 'rows': []}
        with sqlite3.connect(f'file:{path.resolve().as_posix()}?mode=ro', uri=True) as connection:
            try:
                selected_date = trade_date
                if not selected_date:
                    row = connection.execute(
                        f'SELECT MAX(trade_date) FROM {cls.TABLE} WHERE contract_code=?',
                        (contract_code,),
                    ).fetchone()
                    selected_date = row[0] if row and row[0] else None
                if not selected_date:
                    return {'contractCode': contract_code, 'tradeDate': None, 'rows': []}
                rows = connection.execute(
                    f'SELECT timeframe, trade_date, bar_time, signal_type, cross_count, close_price, '
                    'kdj9_rsv, kdj9_k, kdj9_d, kdj9_j, kdj90_rsv, kdj90_k, kdj90_d, kdj90_j, computed_at '
                    f'FROM {cls.TABLE} WHERE contract_code=? AND trade_date=? ORDER BY bar_time ASC',
                    (contract_code, selected_date),
                ).fetchall()
            except sqlite3.OperationalError:
                return {'contractCode': contract_code, 'tradeDate': trade_date, 'rows': []}
        return {
            'contractCode': contract_code,
            'tradeDate': selected_date,
            'rows': [
                {
                    'timeframe': row[0],
                    'tradeDate': str(row[1]),
                    'barTime': int(row[2]),
                    'signalType': row[3],
                    'crossCount': int(row[4] or 0),
                    'closePrice': row[5],
                    'kdj9': {'rsv': row[6], 'k': row[7], 'd': row[8], 'j': row[9]},
                    'kdj90': {'rsv': row[10], 'k': row[11], 'd': row[12], 'j': row[13]},
                    'computedAt': row[14],
                }
                for row in rows
            ],
        }

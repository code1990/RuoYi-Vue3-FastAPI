import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from module_future.dao.future_quote_dao import FutureQuoteDao


class FutureQuoteDaoTest(unittest.TestCase):
    def test_live_page_refreshes_stale_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'future.db'
            with sqlite3.connect(path) as connection:
                connection.executescript('CREATE TABLE t_future_quote (contract_code TEXT, market_code TEXT, product_code TEXT, market_date TEXT, last_px TEXT, px_change TEXT, px_change_rate TEXT, open_px TEXT, high_px TEXT, low_px TEXT, prev_settlement TEXT, payload_json TEXT); CREATE TABLE t_future_product (market_code TEXT, product_code TEXT, market_name TEXT, product_name TEXT);')
                connection.execute("INSERT INTO t_future_quote VALUES ('RB888.XSGE','XSGE','RB','20261001','3000','0','0','3000','3000','3000','3000','{\"prod_name\":\"螺纹主力\",\"contract_unit\":10}')")
                connection.execute("INSERT INTO t_future_product VALUES ('XSGE','RB','上海期货交易所','螺纹钢')")

            class Response:
                def raise_for_status(self): pass
                def json(self): return {'data': {'snapshot': {'fields': ['last_px', 'open_px', 'market_date', 'prod_name', 'contract_unit'], 'RB888.XSGE': [3084, 3093, 20261008, '螺纹主力', 10]}}}

            with patch('module_future.dao.future_quote_dao.requests.get', return_value=Response()):
                rows, _ = FutureQuoteDao.get_page(str(path), 'domestic', None, 1, 50, live=True)
            self.assertEqual((rows[0]['last_px'], rows[0]['market_date']), (3084, '20261008'))

    def test_live_page_uses_continuous_main_contract(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'future.db'
            with sqlite3.connect(path) as connection:
                connection.executescript('CREATE TABLE t_future_quote (contract_code TEXT, market_code TEXT, product_code TEXT, market_date TEXT, last_px TEXT, px_change TEXT, px_change_rate TEXT, open_px TEXT, high_px TEXT, low_px TEXT, prev_settlement TEXT, payload_json TEXT); CREATE TABLE t_future_product (market_code TEXT, product_code TEXT, market_name TEXT, product_name TEXT);')
                connection.execute("INSERT INTO t_future_quote VALUES ('MA888.XZCE','XZCE','MA','20250101','3000','0','0','3000','3000','3000','3000','{\"prod_name\":\"甲醇主力\",\"contract_unit\":10}')")
                connection.execute("INSERT INTO t_future_product VALUES ('XZCE','MA','郑州商品交易所','甲醇')")

            class Response:
                def raise_for_status(self): pass
                def json(self): return {'data': {'snapshot': {'fields': ['last_px', 'market_date', 'prod_name', 'contract_unit'], 'MA888.XZCE': [3625, 20261008, '甲醇主力', 10]}}}

            with patch('module_future.dao.future_quote_dao.requests.get', return_value=Response()):
                rows, _ = FutureQuoteDao.get_page(str(path), 'domestic', None, 1, 50, live=True)
            self.assertEqual((rows[0]['contract_code'], rows[0]['last_px']), ('MA888.XZCE', 3625))

    def test_live_page_discards_contracts_missing_from_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'future.db'
            with sqlite3.connect(path) as connection:
                connection.executescript('CREATE TABLE t_future_quote (contract_code TEXT, market_code TEXT, product_code TEXT, market_date TEXT, last_px TEXT, px_change TEXT, px_change_rate TEXT, open_px TEXT, high_px TEXT, low_px TEXT, prev_settlement TEXT, payload_json TEXT); CREATE TABLE t_future_product (market_code TEXT, product_code TEXT, market_name TEXT, product_name TEXT);')
                connection.execute("INSERT INTO t_future_quote VALUES ('RU2501.XSGE','XSGE','RU','20250101','20000','0','0','20000','20000','20000','20000','{\"prod_name\":\"橡胶主力\",\"contract_unit\":10}')")
                connection.execute("INSERT INTO t_future_product VALUES ('XSGE','RU','上海期货交易所','橡胶')")

            class Response:
                def raise_for_status(self): pass
                def json(self): return {'data': {'snapshot': {'fields': ['last_px']}}}

            with patch('module_future.dao.future_quote_dao.requests.get', return_value=Response()):
                rows, total = FutureQuoteDao.get_page(str(path), 'domestic', None, 1, 50, live=True)
            self.assertEqual((rows, total), ([], 0))

    def test_filters_scope_and_reads_quote_fields(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'future.db'
            with sqlite3.connect(path) as connection:
                connection.executescript('CREATE TABLE t_future_quote (contract_code TEXT, market_code TEXT, product_code TEXT, market_date TEXT, last_px TEXT, px_change TEXT, px_change_rate TEXT, open_px TEXT, high_px TEXT, low_px TEXT, prev_settlement TEXT, payload_json TEXT); CREATE TABLE t_future_product (market_code TEXT, product_code TEXT, market_name TEXT, product_name TEXT);')
                connection.execute("INSERT INTO t_future_quote VALUES ('RU888.XSGE','XSGE','FC.RU','20261001','20000','100','1.2','19900','20100','19800','19900','{\"prod_name\":\"橡胶主力\",\"min5_chgpct\":0.2,\"contract_unit\":10,\"business_amount\":999999}')")
                connection.execute("INSERT INTO t_future_quote VALUES ('RU2610.XSGE','XSGE','FC.RU','20261001','20100','200','2','20000','20200','19900','19900','{\"prod_name\":\"橡胶2610\",\"current_amount\":999,\"business_amount\":100}')")
                connection.execute("INSERT INTO t_future_quote VALUES ('CU888.XSGE','XSGE','FC.CU','20261001','1','1','1','0','1','1','1','{}')")
                connection.execute("INSERT INTO t_future_quote VALUES ('NG001.NYMEX','NYMEX','FC.NG','20261001','3','-0.1','-2','3.1','3.2','2.9','3.1','{}')")
                connection.execute("INSERT INTO t_future_product VALUES ('XSGE','FC.RU','上海期货交易所','橡胶')")
            with patch.object(FutureQuoteDao, '_today', return_value=date(2026, 10, 1)):
                rows, total = FutureQuoteDao.get_page(str(path), 'domestic', None, 1, 50)
            self.assertEqual((total, rows[0]['contract_code'], rows[0]['contract_name'], rows[0]['min5_chgpct'], rows[0]['contract_unit']), (1, 'RU888.XSGE', '橡胶主力', 0.2, 10.0))

    def test_prefers_active_real_contract_and_marks_near_delivery_by_month(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'future.db'
            with sqlite3.connect(path) as connection:
                connection.executescript('CREATE TABLE t_future_quote (contract_code TEXT, market_code TEXT, product_code TEXT, market_date TEXT, last_px TEXT, px_change TEXT, px_change_rate TEXT, open_px TEXT, high_px TEXT, low_px TEXT, prev_settlement TEXT, payload_json TEXT); CREATE TABLE t_future_product (market_code TEXT, product_code TEXT, market_name TEXT, product_name TEXT); CREATE TABLE t_future_contract (thscode TEXT, last_trade_date TEXT);')
                connection.execute("INSERT INTO t_future_quote VALUES ('MA888.XZCE','XZCE','FC.MA','20260920','3000','0','0','3000','3000','3000','3000','{\"prod_name\":\"甲醇主力\",\"business_amount\":999999}')")
                connection.execute("INSERT INTO t_future_quote VALUES ('MA612.XZCE','XZCE','FC.MA','20260915','2900','0','0','2900','2900','2900','2900','{\"prod_name\":\"甲醇2612\",\"business_amount\":9000}')")
                connection.execute("INSERT INTO t_future_quote VALUES ('MA701.XZCE','XZCE','FC.MA','20260920','3000','0','1','3000','3000','3000','3000','{\"prod_name\":\"甲醇2701\",\"business_amount\":5000}')")
                connection.execute("INSERT INTO t_future_quote VALUES ('MA705.XZCE','XZCE','FC.MA','20260920','3100','0','2','3100','3100','3100','3100','{\"prod_name\":\"甲醇2705\",\"business_amount\":1000}')")
                connection.execute("INSERT INTO t_future_product VALUES ('XZCE','FC.MA','郑州商品交易所','甲醇')")
                connection.execute("INSERT INTO t_future_contract VALUES ('MA612.CZC','20260915'), ('MA701.CZC','20261015'), ('MA705.CZC','20270515')")
            with patch.object(FutureQuoteDao, '_today', return_value=date(2026, 9, 20)):
                rows, total = FutureQuoteDao.get_page(str(path), 'domestic', None, 1, 50, contract_mode='real')
            self.assertEqual((total, rows[0]['contract_code'], rows[0]['last_trade_date'], rows[0]['delivery_days'], rows[0]['near_delivery']), (1, 'MA701.XZCE', '2026-10-15', 25, True))

    def test_calculates_opening_profit_effect_and_stock_comparison(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'future.db'
            with sqlite3.connect(path) as connection:
                connection.executescript('CREATE TABLE t_future_quote (contract_code TEXT, market_code TEXT, product_code TEXT, market_date TEXT, last_px TEXT, px_change TEXT, px_change_rate TEXT, open_px TEXT, high_px TEXT, low_px TEXT, prev_settlement TEXT, payload_json TEXT); CREATE TABLE t_future_product (market_code TEXT, product_code TEXT, market_name TEXT, product_name TEXT);')
                connection.execute("INSERT INTO t_future_quote VALUES ('C888.XDCE','XDCE','FC.CORN','20261002','2000','-300','-13','2300','2325','1990','2300','{\"prod_name\":\"玉米主力\",\"contract_unit\":10}')")
                connection.execute("INSERT INTO t_future_quote VALUES ('AU888.XSGE','XSGE','FC.GOLD','20261002','1001','1','0.1','1000','1002','999','1000','{\"prod_name\":\"沪金主力\",\"contract_unit\":1000}')")
                connection.execute("INSERT INTO t_future_product VALUES ('XDCE','FC.CORN','大连商品交易所','玉米')")
            row = FutureQuoteDao.get_profit_effect(str(path))[0]
            self.assertEqual(('做空', row['net_profit'], row['margin'], row['fee']), ('做空', 2997.6, 2300.0, 2.4))
            self.assertAlmostEqual(row['stock_same_move_profit'], -230.24)
            self.assertTrue(any(item['contract_name'] == '沪金主力' and item['net_profit'] == 998 for item in FutureQuoteDao.get_profit_effect(str(path))))


if __name__ == '__main__':
    unittest.main()

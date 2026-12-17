import unittest

import support as s
from mpp_opex.xlsx_reader import XlsxError, read_rows


class XlsxReaderTest(unittest.TestCase):
    def test_ida_y_vuelta(self):
        rows = [["a", 1, 2.5], [None, "b ñ & <x>"], [], ["z"]]
        self.assertEqual(read_rows(s.build_xlsx(rows)), [["a", 1, 2.5], [None, "b ñ & <x>"], [], ["z"]])

    def test_booleanos(self):
        self.assertEqual(read_rows(s.build_xlsx([[True, False, 1]])), [[True, False, 1]])

    def test_no_es_xlsx(self):
        with self.assertRaises(XlsxError):
            read_rows(b"hola")


if __name__ == "__main__":
    unittest.main()

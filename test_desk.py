import io
import unittest
from desk import ROOT, queue, render

DATA = (ROOT/'alerts.csv').read_text().splitlines()
header, a, b = DATA[:3]


def run(*records):
    return queue(io.StringIO('\n'.join([header, *records])))


class TestQueue(unittest.TestCase):
    def test_handoff(self):
        cases = run(*DATA[1:])
        self.assertEqual(len(cases), 6)
        self.assertEqual(sum(len(x) for _, x in cases), 8)
        self.assertEqual(render(cases), (ROOT/'handoff.md').read_text())

    def test_inclusive(self):
        self.assertEqual(len(run(a,b.replace('07:00','15:00'))),1)

    def test_late(self):
        self.assertEqual(len(run(a,b.replace('07:00','15:01'))),2)

    def test_order(self):
        self.assertEqual(run(a,b),run(b,a))

    def test_reverse_time(self):
        self.assertEqual(len(run(a,b.replace('09:', '08:'))),2)

    def test_scope(self):
        for value in [b.replace('ali','noor'), b.replace('pc01','pc02')]:
            self.assertEqual(len(run(a,value)),2)

    def test_nearest(self):
        self.assertEqual(run(a,a.replace('A1','A9').replace('09:00','09:03'),b)[0][0],'A9')

    def test_tie(self):
        self.assertEqual(run(a.replace('A1','A9'),a,b)[0][0],'A1')

    def test_duplicates(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):
            run(a,a)

    def test_malformed(self):
        for row in [a+',extra',a.replace('ali',''),a.replace('Z',''),a.replace('Identity','Endpoint')]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                run(row)

    def test_empty(self):
        with self.assertRaises(ValueError):
            run()

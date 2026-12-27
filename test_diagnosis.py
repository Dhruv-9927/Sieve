import duckdb
import pytest
from research import Query, cohorts


@pytest.mark.parametrize(
    "at,low,high,expected",
    [
        ("diagnosis", 18, 120, {1, 2}),
        ("first_diagnosis", 18, 120, {2}),
        ("first_diagnosis", 0, 18, {1, 2}),
        ("diagnosis", 25, 25, {1}),
    ],
)
def test_anchor(at, low, high, expected):
    with duckdb.connect() as c:
        c.execute("""create table patients as select unnest([1,2,3]) p;
        create table medications(p int, day_at int, age_at int,drug varchar[]);
        create table conditions as select * from (values
        (1,'A',3,25),(1,'A',1,16),(2,'A',4,18),(2,'B',1,10),(3,'B',2,25))
        t(p,code,day_at,age_at)""")
        q = Query(
            drug="", diagnosis="A", lab="", timing="any", at=at, age=low, maximum=high
        )
        assert cohorts(c, q)[-1][1] == expected

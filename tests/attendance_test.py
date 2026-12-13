from pandas import DataFrame
from app.attendance import attendance_table

def test_attendance_table():
    members = DataFrame({"NetID": ["abc12", "xyz34"]})
    check_ins = DataFrame({"NetID": ["abc12", " ABC12 ", "abc12"],
                           "meeting": ["Sep 10", "Sep 10", "Sep 17"]})
    table = attendance_table(check_ins, members)
    assert table.loc["abc12", "rate"] == 100   # duplicate submission ignored
    assert table.loc["xyz34", "rate"] == 0     # never came, still listed
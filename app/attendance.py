from pandas import crosstab

def clean_netids(series):
    return series.astype(str).str.strip().str.lower()   # " ABC12 " -> "abc12"

def attendance_table(check_ins, members):
    """One row per member, one column per meeting (1 = present), plus a rate column."""
    df = check_ins.copy()
    df["netid"] = clean_netids(df["NetID"])
    df = df.drop_duplicates(subset=["netid", "meeting"])     # people who submit twice
    grid = crosstab(df["netid"], df["meeting"])
    roster = clean_netids(members["NetID"]).tolist()
    grid = grid.reindex(roster, fill_value=0)                # members who never came still show up
    grid["rate"] = grid.mean(axis=1) * 100
    return grid
"""Small helpers shared across apps."""


def df_to_table(df, max_rows=None, flag_columns=None):
    """
    Convert a pandas DataFrame into a plain {"columns": [...], "rows": [...]}
    structure that's easy to loop over in a Django template
    (equivalent to what st.dataframe() displayed directly).

    flag_columns: optional list of column names that should render a
    country flag before their value (e.g. ["Team"] or ["Team1", "Team2"]).
    """
    data = df.head(max_rows) if max_rows else df
    columns = list(data.columns)
    rows = data.fillna("").astype(str).values.tolist()

    flag_columns = flag_columns or []
    flag_col_indexes = [columns.index(c) for c in flag_columns if c in columns]

    return {"columns": columns, "rows": rows, "flag_col_indexes": flag_col_indexes}

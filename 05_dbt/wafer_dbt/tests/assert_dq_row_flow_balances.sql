select source_table from {{ ref('dq_row_flow') }}
where staging_rows <> rejected_rows + clean_rows

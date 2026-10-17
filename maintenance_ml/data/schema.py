"""Contrat Pandera des données de maintenance prédictive."""

import pandera.pandas as pa


EXPECTED_COLUMNS = {
    "machine_id",
    "machine_type",
    "air_temperature_k",
    "process_temperature_k",
    "rotational_speed_rpm",
    "torque_nm",
    "tool_wear_min",
    "machine_failure",
}


DATA_SCHEMA = pa.DataFrameSchema(
    {
        "machine_id": pa.Column(str, nullable=False),
        "machine_type": pa.Column(
            str,
            nullable=False,
            checks=pa.Check.isin(["A", "B", "C"]),
        ),
        "air_temperature_k": pa.Column(float, nullable=False),
        "process_temperature_k": pa.Column(float, nullable=False),
        "rotational_speed_rpm": pa.Column(int, nullable=False),
        "torque_nm": pa.Column(float, nullable=False),
        "tool_wear_min": pa.Column(
            int,
            nullable=False,
            checks=pa.Check.ge(0),
        ),
        "machine_failure": pa.Column(
            int,
            nullable=False,
            checks=pa.Check.isin([0, 1]),
        ),
    },
    strict=True,
)

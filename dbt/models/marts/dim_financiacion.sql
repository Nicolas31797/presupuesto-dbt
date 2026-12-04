select distinct
    financiacion_key,
    fuente,
    situacion_fondos,
    recurso_presupuestal
from {{ ref('int_pgn__ejecucion_con_llaves') }}

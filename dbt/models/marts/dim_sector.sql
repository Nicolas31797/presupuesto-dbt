select distinct
    sector_key,
    codigo_sector,
    nombre_sector,
    'NACIONAL' as nivel_gobierno
from {{ ref('int_pgn__ejecucion_con_llaves') }}

union all

select md5('TERRITORIAL'), 'TERRITORIAL', 'GOBIERNO DEPARTAMENTAL', 'TERRITORIAL'

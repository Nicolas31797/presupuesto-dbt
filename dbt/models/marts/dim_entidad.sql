select
    entidad_key,
    codigo_entidad,
    any_value(nombre_entidad) as nombre_entidad,
    any_value(sector_key)     as sector_key,
    'NACIONAL'                as nivel_gobierno
from {{ ref('int_pgn__ejecucion_con_llaves') }}
group by entidad_key, codigo_entidad

union all

select md5('CASANARE|GOBERNACION'), 'GOB-CASANARE', 'GOBERNACION DE CASANARE',
       md5('TERRITORIAL'), 'TERRITORIAL'

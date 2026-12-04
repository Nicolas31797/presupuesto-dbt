-- Agrega las llaves sustitutas de las dimensiones a cada fila del PGN.
select
    md5('PGN|' || codigo_entidad)                                         as entidad_key,
    md5(codigo_sector)                                                    as sector_key,
    md5(concat_ws('|', 'PGN', codigo_entidad, codigo_tipo_gasto, codigo_nivel_2,
                  codigo_nivel_3, codigo_nivel_4, codigo_nivel_5))        as rubro_key,
    md5(concat_ws('|', fuente, situacion_fondos, recurso_presupuestal))   as financiacion_key,
    *
from {{ ref('stg_pgn__ejecucion') }}

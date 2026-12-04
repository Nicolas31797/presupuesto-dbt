-- Una fila por fecha de corte × entidad × rubro (5 niveles) × fuente de financiación.
-- Limpia los espacios duros (U+00A0) que trae la API y tipa las cifras.
with origen as (
    select * from {{ source('crudo', 'pgn') }}
),

limpio as (
    select
        cast(_fecha_corte as date)                                        as fecha_corte,
        trim(codigosector)                                                as codigo_sector,
        trim(replace(nombresector, chr(160), ' '))                        as nombre_sector,
        trim(codigoentidad)                                               as codigo_entidad,
        trim(replace(nombreentidad, chr(160), ' '))                       as nombre_entidad,
        trim(fuente)                                                      as fuente,
        trim(situacion)                                                   as situacion_fondos,
        trim(replace(recursospresupuestales, chr(160), ' '))              as recurso_presupuestal,
        trim(codigoniveluno)                                              as codigo_tipo_gasto,
        trim(replace(nombreniveluno, chr(160), ' '))                      as tipo_gasto,
        trim(codigoniveldos)                                              as codigo_nivel_2,
        trim(replace(nombrenieldos, chr(160), ' '))                       as nombre_nivel_2,
        trim(codigoniveltres)                                             as codigo_nivel_3,
        trim(replace(nombreniveltres, chr(160), ' '))                     as nombre_nivel_3,
        trim(codigocuartonivel)                                           as codigo_nivel_4,
        trim(replace(nombrecuartonivel, chr(160), ' '))                   as nombre_nivel_4,
        trim(codigoquintonivel)                                           as codigo_nivel_5,
        trim(replace(nombrequintonivel, chr(160), ' '))                   as nombre_nivel_5,
        cast(apropiacionvigente as double)                                as apropiacion,
        cast(compromisos as double)                                       as compromisos,
        cast(obligaciones as double)                                      as obligaciones,
        cast(pagos as double)                                             as pagos
    from origen
)

select * from limpio

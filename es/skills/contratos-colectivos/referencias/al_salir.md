# Caso avanzado: lo que se paga al salir

Una jubilación casi no cuesta el primer año y se paga durante décadas. Para compararla con el resto hay que traer esos pagos a pesos de hoy, con supuestos que no vienen en el pliego. Aquí hace falta un actuario certificado.

| Lo que dice el papel | `tipo` | Campos |
|---|---|---|
| Pensión de por vida | `jubilacion` | `puntos` del último sueldo por año de servicio (0.01 es 1%), `servicio` mínimo, `tope`, `incremento` |
| Pago único al jubilarse | `retiro_unico` | `dias` por año de servicio, `servicio` mínimo |
| Meses de sueldo por fallecimiento | `defuncion` | `meses` |

`incremento` indica cuánto sube la pensión cada año; si se omite, sigue a la inflación. Si el pliego no lo aclara, calcula ambas lecturas: 0 e inflación.

## Cómo se corre

1. **Con las demás cláusulas.** `python3 motor/motor.py caso.json` suma la jubilación al costo anual como la reserva que habría que apartar cada año. No es salida de caja: acláralo en el texto.
2. **Sola, a valor de hoy.** Arma otro `caso.json` solo con la cláusula de salida y, si la empresa ofrece algo a cambio, la cláusula que la sustituye. Quita aumentos, vales, `vigente` y cualquier cláusula de jornada, vacaciones o seguro, porque `valor`, `mapa` y `busca` no las aceptan juntas. Agrega `autorizado_valor` (el tope autorizado en pesos de hoy) y corre `python3 motor/motor.py caso.json valor`. Sin `autorizado_valor`, esos comandos no calculan y lo piden. Nunca corras `valor` sin cláusulas de salida.
3. **El reparto.** Con una cláusula `jubilacion`, `python3 motor/motor.py caso.json mapa faltan` busca a quién dar jubilación y a quién fondo de ahorro; `corte` son los años que faltan para jubilarse. En lugar de `faltan` acepta `antiguedad`, donde `corte` son los años en la empresa desde los que aplica la jubilación. Sin `jubilacion` no calcula.
4. **El acuerdo completo.** Pon el acuerdo elegido como segunda propuesta y corre `valor`. Con un corte de seis años, la jubilación lleva `"quien": {"falta_max": 6}` (hasta seis años, incluye el seis) y el fondo lleva `"quien": {"falta_min": 6}` (más de seis años, excluye el seis). Si cada persona elige entre ambas opciones, deja las dos cláusulas sin `quien` y agrega `"elige": true` junto a `nombre`.

Con una cláusula de salida, `busca` también compara a valor de hoy.

## Supuestos que mandan aquí

| Clave | Qué es | Quién lo tiene |
|---|---|---|
| `tasa` | Tasa con la que la empresa descuenta pagos futuros | Finanzas; se compara con el bono del gobierno a 30 años |
| `tasa_persona` | Tasa con la que la gente valora dinero futuro | Supuesto; prueba 10%, 12% y 15% y muestra el cambio |
| `renuncia`, `despido` | Gente que sale antes de cobrar | Bajas de los últimos cinco años |
| `edad_retiro`, `servicio_retiro` | Requisitos para jubilarse (pon en `servicio_retiro` el mismo número que en `servicio` de la cláusula, salvo que la cláusula pida otro mínimo) | La cláusula |
| `se_jubila` | De quienes ya cumplen, parte que se jubila cada año | Historia de la empresa |
| `edad_obligada` | Edad a la que ya se jubilaron todos | Historia de la empresa |
| `mujeres` | Parte de la plantilla que son mujeres | Recursos Humanos |
| `altas` | Años de contrataciones futuras que se cuentan | 0 para la plantilla de hoy; 10 para incluir futuros ingresos |

`factor_rotacion`, `factor_mortalidad` y `factor_invalidez` multiplican las salidas (0.5 es la mitad). La mortalidad viene de la tabla oficial EMSSA-15 con mejora de longevidad y la invalidez, de la EISS-97.

## Qué revisar en el resultado

- `valor` es el costo a valor de hoy; `caja_inicial`, el pago del primer año; `año_mas_caro`, el mayor pago anual y en qué año cae; `balance`, la parte ya ganada por años trabajados.
- `costo_con_fecha_de_nomina`: con antigüedad reconocida, una jubilación puede costar el doble.
- `cabe_en_futuros`: qué parte de cuatro mil futuros simulados cabe en lo autorizado (0.5 es la mitad). Si solo cabe en la mitad, no hay margen.
- `costo_con_10_años_de_contrataciones`: úsalo si lo autorizado cubre a quienes entren después.
- `a_favor_segun_tasa_personal`: cuántas personas prefieren la oferta según cuánto valoren el dinero futuro.
- `sensibilidad`: cuánto se mueve el costo con cada supuesto. Si un cambio razonable voltea la conclusión, dilo en la primera frase.

Pregunta también si la empresa va a fondear la reserva o pagará de caja cada año, con qué nómina se hizo la última valuación actuarial y si han jubilado a personas sin cumplir los requisitos («casos especiales» hacen la regla real más costosa que la escrita).

"""Las tasas, los impuestos y las reglas de la cuenta, con su fuente. Es copia de datos.json."""
import json

DATOS = json.loads(r"""
{
 "actualizado": "2026-12-28",
 "tasa": {
  "bono_pct": 9.3,
  "prima_pct": 4.6,
  "deuda_pct": 11.8,
  "peso_deuda_pct": 25,
  "redondeo_pct": 0.5,
  "tamano": [[10, 10], [40, 7], [200, 4], [1000, 1]]
 },
 "sectores": {
  "alimentos": {"beta": 0.50, "de": "pagina"},
  "agencias_de_autos": {"beta": 0.60, "de": "pagina"},
  "internet": {"beta": 0.55, "de": "pagina"},
  "cines": {"beta": 0.56, "de": "pagina"},
  "software": {"beta": 1.05, "de": "pagina", "sin_deuda": true},
  "abarrotes": {"beta": 0.80, "de": "Retail (Grocery and Food)"},
  "tiendas": {"beta": 0.95, "de": "Retail (Special Lines)"},
  "distribucion": {"beta": 0.78, "de": "Retail (Distributors)"},
  "manufactura": {"beta": 0.87, "de": "Machinery"},
  "materiales": {"beta": 0.93, "de": "Building Materials"},
  "construccion": {"beta": 1.09, "de": "Engineering/Construction"},
  "restaurantes": {"beta": 0.77, "de": "Restaurant/Dining"},
  "hoteles": {"beta": 0.83, "de": "Hotel/Gaming"},
  "transporte": {"beta": 0.85, "de": "Trucking"},
  "servicios": {"beta": 0.77, "de": "Business & Consumer Services"},
  "escuelas_clinicas": {"beta": 0.60, "de": "Education (0.66) y Hospitals/Healthcare Facilities (0.55), a la mitad"},
  "campo": {"beta": 0.81, "de": "Farming/Agriculture", "sin_tope_fiscal": true},
  "otro": {"beta": 0.88, "de": "Total Market (without financials)"}
 },
 "impuestos": {
  "isr_pct": 30,
  "tope_desde_ventas": 50,
  "tope_deducciones": 0.9667,
  "tope_perdidas": 0.5,
  "anos_perdidas": 10,
  "anos_perdidas_con_tope": 20
 },
 "cuenta": {
  "anos": 25,
  "inflacion_pct": 4,
  "crece_despues_pct": 4,
  "crece_despues_si_cae_pct": 3,
  "techo_largo_pct": 6,
  "separa_de_la_tasa_pct": 4,
  "precio_llega": 0.95,
  "fijos_que_se_ajustan": 0.5,
  "anos_para_ajustar_fijos": 5
 },
 "si_falta": {
  "crece_cantidad_pct": 0,
  "crece_precio_pct": 4,
  "invierte_entre_ventas": 0.04,
  "dias_de_ventas": 45,
  "fijos_entre_costos": 0.25,
  "inversion_fija": 0.5,
  "anos_de_inversion_por_venta_nueva": 5,
  "ahorro_entre_costos_repetidos": 0.6,
  "anos_de_ahorro_para_unir": 1.5,
  "clientes_que_se_van": 0.02,
  "anos_del_cliente": 5,
  "anos_de_perdidas": 5
 },
 "fuentes": [
  {"clave": "tasa.bono_pct", "valor": "9.3%", "tipo": "dato", "que": "Lo que paga el gobierno mexicano a diez años. En la subasta del 17 de diciembre de 2026 pagó 9.14% y el 24 de diciembre se compraba y vendía a 9.31%", "quien": "Banco de México, cuadro CF107, subasta de Bonos M a 10 años; el mercado, en Trading Economics", "fecha": "2026-12-24", "url": "https://www.banxico.org.mx/SieInternet/consultarDirectorioInternetAction.do?sector=22&accion=consultarCuadro&idCuadro=CF107&locale=es", "url_2": "https://tradingeconomics.com/mexico/government-bond-yield"},
  {"clave": "tasa.prima_pct", "valor": "4.6%", "tipo": "dato", "que": "Lo que se pide de más por tener acciones y no bonos: 4.62%, con los precios de la bolsa de Estados Unidos. El riesgo de México ya viene en el bono", "quien": "Aswath Damodaran, NYU Stern", "fecha": "2026-12-01", "url": "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/home.htm"},
  {"clave": "sectores", "valor": "beta sin deuda de cada sector", "tipo": "dato", "que": "Cuánto se mueven las acciones del sector contra la bolsa, sin contar su deuda. Son empresas de Estados Unidos; las cinco de la página salen de comparables de cada giro", "quien": "Aswath Damodaran, NYU Stern, Betas by Sector (US)", "fecha": "2026-01-01", "url": "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/Betas.html"},
  {"clave": "tasa.tamano", "valor": "1 a 10 puntos", "tipo": "estimación", "que": "Puntos por ser privada y chica: 1 con ventas de $1,000 millones o más, 4 con $200, 7 con $40 y 10 con $10. No encontramos un dato de México; por eso la cuenta siempre enseña el valor con dos puntos más y dos menos", "quien": "Criterio nuestro", "fecha": "2026-12-28", "url": null},
  {"clave": "tasa.deuda_pct", "valor": "11.8%", "tipo": "estimación", "que": "El bono a diez años más 2.5 puntos. En septiembre de 2026 los bancos prestaban a las empresas a 8.57% en promedio, casi siempre a plazos más cortos", "quien": "Criterio nuestro, contra el informe trimestral del Banco de México", "fecha": "2026-12-26", "url": "https://www.banxico.org.mx/TablasWeb/informes-trimestrales/julio-septiembre-2026/023F8EC2-0A5A-4FFB-845D-22F34845430B.html"},
  {"clave": "tasa.peso_deuda_pct", "valor": "25%", "tipo": "estimación", "que": "La deuda normal de una empresa, como parte de su valor. En software, cero. La deuda de verdad solo entra en lo que recibe el dueño", "quien": "Criterio nuestro", "fecha": "2026-12-28", "url": null},
  {"clave": "impuestos.isr_pct", "valor": "30%", "tipo": "dato", "que": "Impuesto sobre la renta de las empresas", "quien": "Ley del Impuesto sobre la Renta, artículo 9", "fecha": "2026-11-13", "url": "https://www.diputados.gob.mx/LeyesBiblio/pdf/LISR.pdf"},
  {"clave": "impuestos.tope_deducciones", "valor": "96.67%", "tipo": "dato", "que": "Desde el 1 de enero de 2027, una empresa que cobra más de $50 millones al año y tiene utilidad fiscal deduce como máximo 96.67% de sus ingresos: paga por lo menos $1 de cada $100 que vende. Lo que no dedujo lo puede restar en los veinte años siguientes, y la cuenta no lo suma", "quien": "Ley del Impuesto sobre la Renta, artículos 78-A, 78-B y 78-E, Diario Oficial del 13 de noviembre de 2026", "fecha": "2026-11-13", "url": "https://www.diputados.gob.mx/LeyesBiblio/ref/lisr/LISR_ref09_13nov26.pdf"},
  {"clave": "impuestos.tope_perdidas", "valor": "50%", "tipo": "dato", "que": "Las pérdidas fiscales de años anteriores se restan de la utilidad durante diez años. Desde 2027, una empresa que cobra más de $50 millones solo puede restar cada año hasta la mitad de su utilidad, y tiene veinte años", "quien": "Ley del Impuesto sobre la Renta, artículos 57, 58 y 78-C y artículo transitorio segundo, fracción II", "fecha": "2026-11-13", "url": "https://www.diputados.gob.mx/LeyesBiblio/pdf/LISR.pdf"},
  {"clave": "cuenta.inflacion_pct", "valor": "4%", "tipo": "dato", "que": "Inflación con la que suben los precios, los costos de unir empresas y las pérdidas fiscales. Los analistas esperan 3.83% al año de 2027 a 2030 y 3.77% de 2031 a 2034; se redondea a 4%, igual que en la página", "quien": "Banco de México, Encuesta sobre las expectativas de los especialistas en economía del sector privado, diciembre de 2026, cuadro 5", "fecha": "2026-12-15", "url": "https://www.banxico.org.mx/publicaciones-y-prensa/encuestas-sobre-las-expectativas-de-los-especialis/%7B73AEE819-ADD0-ADD5-6102-83EBC6A66290%7D.pdf"},
  {"clave": "cuenta.techo_largo_pct", "valor": "6%", "tipo": "dato", "que": "Lo más que puede crecer una empresa para siempre: 4% de inflación más 1.9% que se espera que crezca la economía mexicana al año en la próxima década", "quien": "Banco de México, la misma encuesta, cuadro 6", "fecha": "2026-12-15", "url": "https://www.banxico.org.mx/publicaciones-y-prensa/encuestas-sobre-las-expectativas-de-los-especialis/%7B73AEE819-ADD0-ADD5-6102-83EBC6A66290%7D.pdf"},
  {"clave": "si_falta", "valor": "varios", "tipo": "estimación", "que": "Lo que se supone cuando falta un dato. Cada uno sale en la lista de supuestos del resultado", "quien": "Criterio nuestro", "fecha": "2026-12-28", "url": null}
 ]
}
""")

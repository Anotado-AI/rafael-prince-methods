# Abre una escuela más barata (caso inventado)

**Lo que se le pidió al asistente:** «Inglés Fácil cobra $790 y va a abrir frente a cuatro planteles más. ¿Igualamos?»

**Lo que contestó:**

No iguales y no saques el plan básico. Si dejas tu precio como está pierdes $4.8 millones al año en los cinco planteles, contra lo que ganas hoy. Con el plan de $950 pierdes $7.3 millones, y si igualas, $17.2 millones, porque Inglés Fácil bajaría más.

La razón es que se va poca gente. En Centro se fue 10% desde febrero, unos 70 alumnos y no 200, y entre los niños solo se fue 8.6%. En cambio, cuando ofreciste el plan básico en Universidad en 2024 se cambiaron 6 de cada 10 niños que pagaban precio completo.

Donde sí te pega es en el club de conversación: ahí se va 31% de los alumnos. Cuida ese grupo con horarios o grupos más chicos antes de tocar el precio.

Su precio real no es $790. Con la inscripción de $1,200 al año, el alumno paga $890 al mes.

Revisa cada mes cuántos alumnos se han ido en total. Si pasan de 115 por plantel, vuelve a hacer la cuenta, porque el plan básico ya convendría.

Lo que supuse: la renta y los maestros de Inglés Fácil, y cuántos alumnos nuevos te escogerían. Ninguno cambia la decisión si me equivoco 20%. Usé solo lo que se ve en la calle y en su volante; no le preguntes a Inglés Fácil por sus precios, porque es ilegal.

**Cómo se llegó ahí**

```bash
python3 decidir.py medir alumnos_por_plantel.csv --desde 2026-02-01 --donde "Plantel=Centro"
python3 decidir.py caso.json
```

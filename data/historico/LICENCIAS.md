# Series de largo plazo: licencias

Cada archivo de esta carpeta es un extracto de una base histórica pública: solo Bolivia y, salvo que la ficha
diga otra cosa, solo años desde 1900. La ficha de cada serie, con su cita completa, su licencia y su fecha de
descarga, está en `fuentes.json`. Los archivos se regeneran con `python -m collectors.historico <fuente>`.

| Archivos | Fuente | Licencia | Cambios hechos |
|---|---|---|---|
| `maddison_*.csv` | Maddison Project Database 2023: Bolt y van Zanden (2024), doi:10.34894/INZBF2 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | solo Bolivia, tramos continuos (PIB por habitante desde 1890, población desde 1900); redondeo a 1 decimal |
| `atlas_*.csv` | Atlas of Economic Complexity, Harvard Growth Lab: International Trade Data (SITC, Rev. 2), doi:10.7910/DVN/H8SFD2 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (dominio público; el Atlas pide citarlo junto con UN Comtrade) | solo Bolivia; exportaciones en millones de USD; participaciones agrupando divisiones SITC (ver `GRUPOS_SITC` en `collectors/historico.py`) |
| `clio_*.csv` | Clio Infra (IISG), un depósito de DataverseNL por indicador (DOI en la ficha) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | solo Bolivia y desde 1900; el tipo de cambio de 1920-1921 pasa de bolivianos antiguos a bolivianos de hoy |

**Los archivos `clio_*.csv` se distribuyen bajo CC BY-SA 4.0** (la licencia "compartir igual" de su fuente): quien
los reutilice debe mantener esa licencia. El resto del repositorio no cambia de licencia por contenerlos.

Para Maddison, su política de citas pide citar también el trabajo original del país cada vez que los datos se
muestran en un gráfico. Para Bolivia es Herranz-Loncán y Peres-Cajías (2016), *Cliometrica* 10: 99-128.

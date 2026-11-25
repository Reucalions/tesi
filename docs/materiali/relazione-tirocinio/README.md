# Relazione di fine tirocinio

Documento breve e discorsivo sulla prima parte del lavoro: ricerca e studio
delle tecnologie, poi realizzazione e verifica del primo prototipo mockup.
Esclude le integrazioni reali e le nuove implementazioni successive.

- [PDF per la consegna](RelazioneFineTirocinio_AlessandroCosta.pdf): **2 pagine**, entro il massimo di 3.
- [Word modificabile](RelazioneFineTirocinio_AlessandroCosta.docx).
- [Testo Markdown](relazione.md) e [contenuto sorgente](contenuto.json).

Font **PT Sans**, già utilizzato nei materiali del Politecnico di Bari;
corpo 12 punti. Il PDF incorpora i caratteri utilizzati, il DOCX incorpora
le quattro varianti del font con licenza OFL già presenti in `../fonts/`.
Due sezioni, senza frontespizio separato, tabelle o elenchi nel testo della relazione.

I contenuti derivano dalla relazione storica del mockup, dal registro delle fonti
e dalla documentazione dei quattro scenari. Dati simulati, agenti effettivi e
servizi esterni previsti sono distinti. Non sono state eseguite nuove prove.

`verifica.json` registra conteggio delle pagine PDF, font incorporati, identità
dei paragrafi PDF/Word rispetto al sorgente e assenza di testo fuori pagina.
Le due pagine PDF sono state ispezionate visivamente; le anteprime sono nella
stessa cartella. La paginazione nativa Word non è stata verificata e può variare
con l'editor; il limite di consegna è verificato sul PDF. I 38 file preesistenti
del report completo e dei Word manuali controllati dal generatore sono invariati.

Generazione in un ambiente documentale separato:

```sh
python3 -m venv /tmp/tesi-tirocinio-docs
/tmp/tesi-tirocinio-docs/bin/python -m pip install -r docs/materiali/relazione-tirocinio/requirements.txt
/tmp/tesi-tirocinio-docs/bin/python -I docs/materiali/relazione-tirocinio/genera_relazione.py
```

Il generatore scrive soltanto in questa cartella. Conservare eventuali successive
revisioni manuali del nuovo DOCX prima di rigenerarlo.

# Currency Strength — report settimanale

Pubblicato su https://gianmarcomarzotto.com/currency/ (anteprima pubblica) e in una cartella VIP per settimana.

- `weeks/<anno>-w<NN>.json` — dati della settimana (IT + EN)
- `tools/build.py` — genera le pagine; `tools/publish.py` — le dispone nel sito (eseguito da GitHub Actions)
- Ogni push di un nuovo JSON ricostruisce il sito. Se il secret `DISCORD_WEBHOOK_URL` è impostato, la prima pubblicazione di una settimana viene annunciata su Discord.

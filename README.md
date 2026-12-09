# rsi2-bot

Bot de paper trading sur Alpaca. Il applique la règle RSI(2) de Larry Connors à SPY, QQQ, IWM et DIA (25 % du capital chacun, achat seulement).
- Achat si le RSI(2) passe sous 10 et que la clôture est au-dessus de la moyenne 200 jours.
- Vente quand la clôture repasse au-dessus de la moyenne 5 jours.
- GitHub Actions le lance chaque jour de bourse à 15h30 (heure de New York). Il refuse le compte réel.
- Clés dans les secrets du dépôt : `APCA_API_KEY_ID`, `APCA_API_SECRET_KEY`. Journal sur la branche `trading-journal`.

Ce n'est pas un conseil d'investissement. Paper trading uniquement.

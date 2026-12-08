# Le robot d'alertes

Le robot surveille quelques actions américaines toutes les 5 minutes pendant
que la bourse de New York est ouverte (15 h 30 à 22 h, heure de Paris). Il vous
envoie une notification sur votre téléphone quand la règle dit :

- **ENTRÉE** : l'action vient de clôturer au-dessus du plus haut de ses
  15 premières minutes. La notification donne le prix d'entrée, le stop et
  l'objectif.
- **SORTIE : stop touché** : le prix est descendu jusqu'au stop.
- **SORTIE : objectif touché** : le prix est monté jusqu'à l'objectif.
- **SORTIE : fin de journée** : il est 21 h 55 à Paris (15 h 55 à New York),
  et la règle dit de tout fermer avant la clôture.

> **Sans `--demo` ni `--live`, le robot ne passe aucun ordre.** Avec `--demo`,
> il passe les ordres sur un compte d'entraînement, avec de l'argent fictif.
> Avec `--live`, il les passe sur votre compte réel, après votre « oui ».
> Ses alertes sont des signaux calculés par une règle,
> pas un conseil financier. La règle se trompe souvent, et la plupart des day
> traders perdent de l'argent. Les données Yahoo sont gratuites et peuvent
> avoir du retard. C'est toujours vous qui décidez, chez votre courtier.

## Installation (une seule fois)

1. **Python** : installez Python 3 depuis https://www.python.org/downloads/
   (sur Windows, cochez « Add Python to PATH »). Rien d'autre à installer.
2. **Le dépôt** : sur la page GitHub du dépôt, cliquez sur le bouton vert
   **Code**, puis **Download ZIP**, et décompressez-le, par exemple dans vos
   Documents.
3. **L'application ntfy** : installez l'application gratuite **ntfy** sur
   votre téléphone (App Store ou Google Play).
4. **Le réglage** : ouvrez un terminal (Windows : « Invite de commandes » ;
   Mac : « Terminal »), allez dans le dossier décompressé et lancez :

   ```
   cd Documents/day-trader-skill-main
   python3 robot/robot.py setup
   ```

   Sur Windows, tapez `python` au lieu de `python3`.

   Le robot affiche un nom de canal, comme `trader-robot-3f9a1c2b7d4e8a60`.
   Dans l'application ntfy, touchez **+** et abonnez-vous à ce nom. Une
   notification de test arrive sur votre téléphone. Gardez ce nom pour vous :
   toute personne qui le connaît peut lire vos alertes.

## Chaque jour de bourse

Avant 15 h 30 (heure de Paris), dans le même dossier :

```
python3 robot/robot.py run
```

Laissez la fenêtre ouverte et l'ordinateur allumé, sans mise en veille,
jusqu'à 22 h. Si vous le lancez plus tôt, il attend l'ouverture tout seul.
Pour l'arrêter, faites **Ctrl + C**.

Tout ce que la fenêtre affiche est aussi écrit dans `trader/robot_log.txt` :
si le robot s'est arrêté ou n'a rien envoyé, ouvrez ce fichier (ou envoyez-le)
pour voir ce qui s'est passé. Une panne passagère (réseau, Yahoo, Alpaca) ne
l'arrête plus : il note l'erreur et réessaie une minute plus tard. Sous Windows,
il coupe aussi le mode « Sélectionner » de sa fenêtre, qui le mettait en pause
après un simple clic.

Autres commandes :

| commande | ce qu'elle fait |
| --- | --- |
| `python3 robot/robot.py status` | les signaux du jour |
| `python3 robot/robot.py test` | renvoie une notification de test |
| `python3 robot/robot.py run --once` | un seul passage, puis s'arrête |

## S'exercer sur un compte démo (Alpaca)

En mode démo, le robot passe **lui-même** les ordres, mais sur un compte
d'entraînement **Alpaca**, avec de l'argent fictif (100 000 $ au départ).
Vous voyez ainsi ce que la règle aurait donné, sans risquer un centime.

**Pourquoi Alpaca ?** Le compte démo (« Paper Trading ») est gratuit, s'ouvre
avec une simple adresse e-mail, depuis la France aussi, et son API est faite
pour les robots. C'est aussi le courtier déjà prévu par `/trader-broker`.

**Pourquoi pas un autre courtier ?**
- **Interactive Brokers** a aussi un compte démo, mais il faut d'abord ouvrir
  un vrai compte, et laisser son logiciel (TWS ou IB Gateway) ouvert pendant
  que le robot tourne. C'est possible plus tard.
- **eToro, Trade Republic, Boursorama, Degiro** n'ont pas d'API publique pour
  passer des ordres : aucun robot ne peut s'y brancher proprement.

### Mise en route

1. Créez un compte sur https://alpaca.markets (bouton « Sign Up »). Pas besoin
   de verser d'argent pour le compte démo.
2. Dans le tableau de bord, vérifiez que vous êtes sur **Paper Trading** (en
   haut à gauche), puis, dans la partie « API Keys », cliquez sur
   **Generate New Keys**. Notez la *Key* et le *Secret*. Le secret ne
   s'affiche qu'une fois.
3. Dans le terminal, dans le dossier du robot :

   ```
   python3 robot/robot.py demo-setup
   ```

   Collez la *Key*, puis le *Secret*. Le secret reste invisible pendant que
   vous le collez, c'est normal. Le robot vérifie les clés et affiche la valeur
   du compte démo. Les clés restent sur votre ordinateur, dans
   `trader/alpaca_keys.json`. **Ne les envoyez jamais dans une conversation**,
   ni à moi, ni à personne.
4. Chaque jour de bourse :

   ```
   python3 robot/robot.py run --demo
   ```

### Ce qu'il fait en mode démo

**Les notifications de vos trades** utilisent les vrais prix confirmés par
Alpaca, pas des estimations :

- 🛒 **ACHAT EXÉCUTÉ** : le nombre d'actions et le prix réellement payé.
- 💰 **GAIN TSLA (objectif) : +98,02 $** ou 🔻 **PERTE TSLA (stop) : -50,70 $** :
  le prix de vente réel, le résultat en dollars et en pourcentage, et le
  résultat cumulé de la journée.
- ⏰ **SORTIE : fin de journée** : la vente de 21 h 55, avec son résultat.
- 📊 **Bilan du jour**, vers 21 h 55, avec le résultat du jour dans le titre :
  - la valeur du compte et sa variation depuis la veille ;
  - chaque trade du jour (achat, vente, gain ou perte), le résultat du jour,
    les gagnants et les perdants ;
  - les signaux non pris, et pourquoi (limite du jour, plan refusé…) ;
  - **depuis le début** : le nombre de jours, de trades et de gagnants, le
    résultat cumulé, le meilleur et le pire jour, et la valeur du compte
    au départ et aujourd'hui. L'historique est gardé dans
    `trader/robot_journal_demo.json` (et `robot_journal_reel.json` pour le
    compte réel).

Le robot interroge Alpaca toutes les 5 minutes, donc une notification peut
arriver quelques minutes après la vente.

- **Au signal d'entrée** : il calcule le nombre d'actions avec les règles de
  `trader-budget` (au plus 50 $ de perte si le stop est touché, au plus 75 %
  de 5 000 $ par position, en gardant 10 % de réserve). Il envoie ensuite un
  achat au marché avec le stop et l'objectif posés directement chez Alpaca (un
  ordre « bracket »).
- **Au stop ou à l'objectif** : Alpaca vend tout seul. Le robot vous prévient.
- **À 21 h 55, heure de Paris** : il annule les ordres restants, vend ce qui
  reste, puis vous envoie le **bilan du jour** (valeur du compte démo et
  achats du jour).
- **Si la perte du jour atteint 150 $**, il n'achète plus rien jusqu'au
  lendemain.
- Il ne peut parler **qu'au compte démo**. L'adresse du compte réel d'Alpaca
  n'est pas dans le programme.

Ces chiffres se règlent dans la partie `"demo"` de `trader/robot.json` :
`budget`, `max_loss_per_trade_usd`, `max_position_pct`, `cash_buffer_pct`,
`max_daily_loss_usd`, `min_reward_risk`.

Le compte démo est plus gentil que la réalité : les ordres y sont exécutés au
prix affiché, sans attente ni manque d'acheteurs. Un résultat positif en démo
ne garantit pas un résultat positif avec de l'argent réel.

## Plus tard : passer au compte réel

Quand vous aurez assez pratiqué en démo, le même robot peut passer les ordres
sur votre **vrai compte Alpaca**, avec votre argent. Il garde les mêmes règles,
avec des sécurités en plus.

**Avant de le faire :**
- Pratiquez **plusieurs semaines** en démo, et regardez les bilans. Si la
  règle perd de l'argent fictif, elle perdra de l'argent réel.
- Ne mettez que de l'argent que vous pouvez perdre. La plupart des day
  traders perdent de l'argent.
- **Ouvrir un compte réel chez Alpaca** depuis la France se fait sur leur
  site, avec une pièce d'identité et un virement. Vérifiez chez eux que votre
  pays est accepté et quels sont les frais (change euro-dollar, virement).
- **Règle américaine du « pattern day trader »** : sur un compte à marge de
  moins de 25 000 $, les États-Unis limitent le nombre d'allers-retours dans
  la journée (3 sur 5 jours de bourse). Cette règle est en cours de
  changement : vérifiez la règle actuelle chez Alpaca. Si Alpaca refuse un
  ordre pour cette raison, le robot vous le dit.
- **Impôts en France** : les gains sont imposables (flat tax), et un compte à
  l'étranger se déclare chaque année (formulaire 3916). Renseignez-vous auprès
  des impôts ou d'un conseiller.

**Mise en route :**

1. Dans le tableau de bord Alpaca, passez sur **Live Trading**, puis créez des
   clés API. Ce sont d'**autres** clés que celles du compte démo.
2. Lancez :

   ```
   python3 robot/robot.py live-setup
   ```

   Le robot vous demande de taper `J'ACCEPTE DE RISQUER MON ARGENT`, puis les
   clés du compte réel. Il les vérifie, puis les garde sur votre ordinateur
   dans `trader/alpaca_live_keys.json`, à part des clés démo.
3. Chaque jour de bourse :

   ```
   python3 robot/robot.py run --live
   ```

   Au démarrage, tapez `REEL` pour confirmer.

**Les sécurités du compte réel :**
- **Chaque achat attend votre « oui »** tapé dans le terminal. Sans réponse
  dans les 2 minutes, il n'y a pas d'achat. Vous devez donc être devant
  l'ordinateur.
- Les plafonds sont **plus bas** qu'en démo : 1 000 $ de budget, 20 $ de perte
  max par achat, 60 $ de perte max par jour, et 2 achats par jour au plus. Ils
  se règlent dans la partie `"live"` de `trader/robot.json`.
- Les clés démo et les clés réelles ne se mélangent jamais. `--demo` ne peut
  pas toucher au compte réel.
- **Pour tout arrêter**, faites Ctrl + C dans le terminal. Les stops déjà
  posés chez Alpaca restent actifs, et vous pouvez vendre à la main dans
  l'application Alpaca.
- **Pour désactiver le compte réel**, mettez `"enabled": false` dans la partie
  `"live"` de `trader/robot.json`.

Il existe un réglage `"confirm_each_order": false` pour que le robot achète
sans vous demander. **Je le déconseille** : une erreur de données ou de règle
pourrait passer plusieurs ordres avant que vous ne le voyiez.

## Réglages

Ils sont dans `trader/robot.json`, à modifier avec n'importe quel éditeur de
texte :

| réglage | par défaut | rôle |
| --- | --- | --- |
| `symbols` | les 10 ETF principaux et les 30 grandes actions les plus échangées (liste `tout`) | les valeurs surveillées : changez-les avec `python robot/robot.py liste` |
| `use_watchlist` | `false` | `true` : surveiller plutôt les actions trouvées par `/trader-scanner` |
| `max_signals_per_day` | `3` | au-delà, plus de nouvelle entrée ce jour-là |
| `target_r` | `2` | objectif = 2 fois la distance entre l'entrée et le stop |
| `flat_by` | `15:55` | heure de sortie, heure de New York |
| `no_entries_after` | `15:30` | plus de nouvelle entrée après cette heure, heure de New York |

## Les valeurs surveillées

```
python robot/robot.py liste            # voir la liste actuelle
python robot/robot.py liste tout       # 10 ETF principaux + 30 grandes actions (par défaut)
python robot/robot.py liste etf        # seulement les ETF
python robot/robot.py liste actions    # seulement les 30 grandes actions
python robot/robot.py liste AAPL,SPY   # votre propre liste
```

- **ETF** : SPY (S&P 500), QQQ (Nasdaq 100), IWM (petites sociétés), DIA (Dow
  Jones), XLK (technologie), XLF (finance), XLE (énergie), XLV (santé), SMH
  (semi-conducteurs), GLD (or).
- **Actions** : les 30 grandes actions américaines les plus échangées. Ce sont
  les plus faciles à acheter et à vendre vite, pas une sélection de « bonnes »
  actions : aucune liste ne dit d'avance lesquelles vont monter.
- Plus de valeurs donnent plus de signaux, mais la limite d'achats par jour
  reste la même (3 en démo). Ce sont les premiers signaux de la journée qui
  passent.
- **Compte réel, depuis l'Europe** : la réglementation européenne (PRIIPs)
  empêche souvent les particuliers d'acheter des ETF américains. En démo, ça
  marche. En réel, Alpaca peut refuser l'ordre, et le robot vous le dira.

## Les règles exactes

Le robot réutilise les règles des skills, sans les modifier :

- **Entrée** (`trader-entry`) : la plage d'ouverture correspond aux trois
  barres de 5 minutes de 9 h 30, 9 h 35 et 9 h 40, heure de New York. Le signal
  est donné à la clôture de la première barre qui termine au-dessus du plus
  haut de cette plage. Une simple mèche au-dessus ne compte pas. Il n'y a pas
  d'entrée avant 9 h 45 ni après 15 h 30.
- **Stop** (`trader-exit`) : le milieu de la plage d'ouverture, arrondi au
  centime inférieur. Le plan est refusé si le stop est trop serré.
- **Objectif** : 2R, c'est-à-dire l'entrée plus deux fois la distance entre
  l'entrée et le stop.
- **Si le stop et l'objectif sont touchés dans la même barre**, on ne sait pas
  lequel est venu en premier, donc le robot compte le stop.
- **Lancé en retard**, le robot ignore les signaux de plus de 15 minutes : il
  est trop tard pour eux.
- **Les jours fériés** et les fermetures anticipées à 13 h (New York) sont dans
  le calendrier. Ces jours-là, la sortie de fin de journée est donnée à
  12 h 55, heure de New York.

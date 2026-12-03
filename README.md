# Table Cocktail Launcher

Menu de jeux pour la **table cocktail MMI Reims** : un écran posé à plat, 4 joueurs autour
(bas, gauche, haut, droite), 3 boutons chacun (B0 à B11) et un bouton Home (joystick de façade).

## ▶ Jouer sur la table : rien à installer

Sur le PC de la table, connecté à internet :

1. Ouvrir **Chrome** ou **Edge** sur **<https://tatrishvili.github.io/table-cocktail-launcher/>**
2. Appuyer sur **F11** (plein écran).
3. Appuyer une fois sur n'importe quel bouton de la table (le navigateur ne voit la table qu'après un premier appui).

Aucun dossier, aucun fichier à copier sur le PC de la table. Les nouvelles versions arrivent toutes seules
après chaque `git push` (recharger la page avec **F5**).

Dans le menu : bouton de **gauche** = jeu précédent, **milieu** = jouer, **droite** = jeu suivant.
Pendant un jeu : **maintenir le bouton Home 3 s** = retour au menu.
Pour vérifier la table, lancer d'abord **Testeur de la table** : chaque bouton s'allume à la place de son joueur.

---

## Présentation

Inspiré de [anatidae-arcade](https://github.com/XariusExcl/anatidae-arcade), adapté à la table :

- **lisible des 4 côtés** : un bandeau par côté, tourné vers sa place, affiche le jeu choisi ;
  le panneau central se tourne vers le dernier joueur qui a appuyé sur un bouton ;
- **navigation avec les boutons de la table** (ou le clavier de secours du Table Cocktail Toolkit) ;
- **retour au menu** : le jeu se ferme, *ou* on maintient le joystick, *ou* personne ne joue pendant 3 min ;
- **mode démo** quand personne n'utilise le menu (vidéo `web/attract.mp4` si elle existe).

Deux façons de l'utiliser :

| | **Site web** (recommandé) | **Avec serveur** (`lancer.bat`) |
|---|---|---|
| Sur la table | ouvrir **<https://tatrishvili.github.io/table-cocktail-launcher/>** | installer Python, lancer `lancer.bat` |
| Jeux | web (WebGL / HTML) | web **et** Windows (`.exe`) |
| Mises à jour | automatiques (push sur GitHub) | `git pull` au démarrage |

---

## Commandes du menu

Chaque joueur utilise **ses** 3 boutons, de gauche à droite vu depuis sa place :

| Bouton            | Action          |
|-------------------|-----------------|
| gauche (slot 0)   | jeu précédent   |
| milieu (slot 1)   | **jouer**       |
| droite (slot 2)   | jeu suivant     |
| Home (joystick)   | jouer           |

Clavier de secours (le même que le Table Cocktail Toolkit, positions physiques donc AZERTY aussi) :

| Place   | Boutons   | Touches                     |
|---------|-----------|-----------------------------|
| bas     | B0 B1 B2  | `1` `2` `3`                 |
| gauche  | B3 B4 B5  | `Q` `W` `E` (`A` `Z` `E` en AZERTY) |
| haut    | B6 B7 B8  | `7` `8` `9`                 |
| droite  | B9 B10 B11| `U` `I` `O`                 |
| Home    | axe 0 = -1| `Retour arrière`            |

Sur un PC normal, `←` `Entrée` `→` marchent aussi (joueur du bas).

**Pendant une partie**, maintenir le bouton Home (le joystick de façade, vu comme l'axe 0 à -1) ramène au menu :
les jeux Unity avec le Table Cocktail Toolkit reviennent eux-mêmes au bout de 2 s ;
pour les autres, le menu les arrête au bout de 3 s.

---

## Sur la table : version site web (rien à installer)

Le menu et les jeux web sont publiés par **GitHub Pages** :
**<https://tatrishvili.github.io/table-cocktail-launcher/>**

1. Sur le PC de la table, ouvrir ce lien dans **Chrome** ou **Edge**.
2. Appuyer sur **F11** pour le plein écran.
3. Appuyer une première fois sur un bouton de la table : le navigateur ne « voit » la table qu'après un premier appui.

C'est tout. Pour lancer le menu automatiquement au démarrage de Windows, faire un raccourci vers :
`"C:\Program Files\Google\Chrome\Application\chrome.exe" --kiosk https://tatrishvili.github.io/table-cocktail-launcher/`
et le mettre dans le dossier `shell:startup` (`Win + R`, taper `shell:startup`).
`--kiosk` = plein écran sans barres ; `Alt + F4` pour fermer.

Le site se met à jour tout seul à chaque `git push` (une à deux minutes plus tard) ; le menu se recharge
de lui-même quand il est resté inactif plus d'une heure.

**Activer GitHub Pages (une seule fois)** : sur GitHub, dépôt `table-cocktail-launcher` →
*Settings* → *Pages* → *Build and deployment* : *Source* = **Deploy from a branch**,
*Branch* = **main**, dossier **/ (root)** → *Save*.

Dans cette version, les jeux Windows (`.exe`) ne sont pas proposés (un site web ne peut pas lancer de programme),
et le retour au menu (joystick maintenu 3 s, 3 min sans action) est géré par la page du menu.

---

## Essayer sur son PC

Ouvrir directement `index.html` ne marche pas (le navigateur bloque les jeux en `file://`) : il faut un petit serveur.

```powershell
git clone https://github.com/tatrishvili/table-cocktail-launcher.git
cd table-cocktail-launcher
python launcher.py --no-browser
```

Puis ouvrir <http://localhost:3000>. Sans `--no-browser`, le lanceur ouvre Chrome (ou Edge) en plein écran
(mode kiosque) : `Alt+F4` pour en sortir.

Avec ce serveur, le menu montre aussi la version Windows de TempOctopus : elle apparaît « À INSTALLER »
tant que son build n'est pas téléchargé (`installer-jeux.bat`, voir plus bas).
**TempOctopus (web)** et le **Testeur de la table** marchent tout de suite.

---

## Sur la table : version avec serveur (pour les jeux Windows)

Seulement si l'on veut aussi les jeux `.exe`. Tout passe par GitHub : pas besoin de clé USB.

1. **Installer Python 3** : <https://www.python.org/downloads/> (cocher *Add python.exe to PATH*)
   ou dans un terminal `winget install Python.Python.3.12`.
2. **Installer Git** (pour les mises à jour automatiques) : <https://git-scm.com/download/win>
   ou `winget install Git.Git`. Sans Git, télécharger le zip du dépôt (bouton *Code → Download ZIP*).
3. **Récupérer le lanceur**, par exemple dans `C:\Table` :
   ```powershell
   git clone https://github.com/tatrishvili/table-cocktail-launcher.git C:\Table\table-cocktail-launcher
   ```
4. **Télécharger les jeux** : double-cliquer sur `installer-jeux.bat`.
   Il télécharge chaque jeu qui a un lien `download` dans son `info.json` (ex. : TempOctopus depuis ses Releases GitHub).
5. **Lancer** : double-cliquer sur `lancer.bat`. Il récupère d'abord la dernière version du lanceur (`git pull`),
   puis ouvre le menu en plein écran.
6. **Démarrage automatique** avec Windows : `Win + R`, taper `shell:startup`, et y mettre un
   **raccourci** vers `lancer.bat`.

Mettre un jeu à jour sur la table : publier une nouvelle Release du jeu sur GitHub,
puis lancer `installer-jeux.bat --update` sur la table.

### Réglages (`config.json`)

| Clé               | Défaut | Rôle |
|-------------------|--------|------|
| `port`            | 3000   | port du menu (`http://localhost:3000`) |
| `idleSeconds`     | 180    | partie en cours : retour au menu après ce temps sans action (0 = jamais) |
| `holdSeconds`     | 3      | partie en cours : maintien du joystick pour revenir au menu |
| `menuIdleSeconds` | 60     | menu : mode démo après ce temps sans action |
| `browser`         | `auto` | `auto` (Chrome puis Edge), `chrome`, `edge` ou chemin d'un navigateur |
| `focusFix`        | true   | remet le jeu, puis le menu, au premier plan |

Le retour automatique (joystick maintenu, inactivité) pendant les jeux marche sous Windows :
le lanceur lit la table directement, même quand le jeu a le focus.

---

## Ajouter un jeu

Un jeu = un dossier dans `games/` :

```
games/
  mon-jeu/
    info.json        obligatoire
    thumbnail.png    image 16:9 (aussi .jpg, .webp, .svg)
    build/           le jeu (pas envoyé sur Git, voir plus bas)
```

**Important pour la version site web** : après avoir ajouté, retiré ou modifié un jeu, mettre à jour
la liste des jeux puis l'envoyer sur GitHub :

```powershell
python launcher.py --index
git add -A
git commit -m "ajout de mon jeu"
git push
```

(`--index` écrit `games/games.json`, la liste que lit le menu sur GitHub Pages.
`lancer.bat` la met aussi à jour à chaque démarrage.)

### `info.json`

```json
{
  "title": "Mon jeu",
  "description": "Une ou deux phrases pour donner envie de jouer.",
  "authors": "Prénom Nom, Prénom Nom",
  "players": "2 à 4",
  "year": 2026,
  "color": "#ff7a68",
  "order": 10,

  "type": "exe",
  "exe": "build/MonJeu.exe",
  "args": [],
  "download": "https://github.com/MOI/mon-jeu/releases/latest/download/MonJeu-windows.zip"
}
```

| Champ         | Rôle |
|---------------|------|
| `title`, `description`, `authors`, `players`, `year` | affichés dans le menu |
| `color`       | couleur d'accent du menu quand le jeu est choisi |
| `order`       | ordre dans le menu (petit = en premier), puis ordre alphabétique |
| `type`        | `exe` (build Windows) ou `web` (page HTML / build WebGL) |
| `exe`         | chemin du `.exe`, depuis le dossier du jeu |
| `args`        | arguments passés au `.exe` (ex. `["-screen-fullscreen", "1"]`) |
| `web`         | page à ouvrir pour un jeu web (`index.html` par défaut) |
| `download`    | lien d'un **zip** du jeu, téléchargé par `installer-jeux.bat` dans `build/` |
| `installDir`  | dossier où décompresser le zip (`build` par défaut) |

### Jeu Unity pour Windows

1. Build Windows du jeu, puis compresser **le contenu** du dossier de build en zip
   (le `.exe` à la racine du zip, ou dans un seul sous-dossier : les deux marchent).
2. Sur GitHub, dans le dépôt du jeu : *Releases → Draft a new release*, ajouter le zip
   (ex. `TempOctopus-windows.zip`) et publier.
3. Le lien `https://github.com/<compte>/<jeu>/releases/latest/download/<nom-du-zip>` pointe toujours
   vers la dernière version : le mettre dans `download`.
4. Ajouter le dossier `games/<jeu>/` (avec `info.json` et `thumbnail.png`) à ce dépôt, commit, push.
5. Sur la table : `lancer.bat` récupère le nouveau dossier, `installer-jeux.bat` télécharge le jeu.

Pour revenir au menu, le jeu n'a qu'à **se fermer** (`Application.Quit()`).
Le [Table Cocktail Toolkit](https://github.com/tatrishvili/Toolkit-table-cocktail) le fait déjà
quand on maintient le joystick 2 s. Mettre le jeu en plein écran
(*Player Settings → Resolution → Fullscreen Window*).

### Jeu web (HTML ou Unity WebGL)

Mettre les fichiers dans le dossier du jeu (ou dans un zip `download`) avec `"type": "web"`.
Le jeu s'ouvre en plein écran par-dessus le menu, servi par le lanceur.

Pour lire la table dans une page web, utiliser le script fourni par le lanceur
(même numérotation que le toolkit Unity) :

```html
<script src="/table.js"></script>
<script>
  Table.on('down', (bouton, place, slot) => console.log('B' + bouton, place, slot));
  Table.on('joystick', (pousse) => { /* ... */ });
  // Revenir au menu :
  Table.backToMenu();
</script>
```

Voir `games/testeur-table/index.html` comme exemple.

Unity WebGL : dans *Player Settings → Publishing Settings*, mettre *Compression Format* sur **Gzip**
ou **Disabled** (Brotli ne marche pas en `http://localhost`). Sur WebGL, `Application.Quit()` ne fait
rien : maintenir le joystick 3 s (lanceur) ou appeler `Table.backToMenu()` en JavaScript.

### TempOctopus en version web (WebGL)

Le menu propose deux TempOctopus : **TempOctopus** (build Windows, téléchargé par `installer-jeux.bat`)
et **TempOctopus (web)** (build WebGL, rangé directement dans `games/tempoctopus-web/` :
`lancer.bat` le récupère avec `git pull`, rien à installer).

Refaire le build web, dans le projet Unity TempOctopus :

1. Menu **TempOctopus → Build WebGL** (script `Assets/TempOctopus/Editor/WebGLBuilder.cs`,
   modèle plein écran `Assets/WebGLTemplates/TableCocktail/`).
2. Copier le contenu de `Builds/WebGL/` (`index.html` et `Build/`) dans `games/tempoctopus-web/`
   de ce dépôt, puis commit et push.

Le build est en Gzip avec décompression dans le navigateur : il marche sur n'importe quel serveur.

### Vidéo de démo

Déposer une vidéo `web/attract.mp4` : elle tourne en boucle quand personne n'utilise le menu.
Sans vidéo, le menu fait défiler les jeux en se tournant vers chaque côté.

---

## Comment ça marche

```
lancer.bat
  └─ launcher.py  (Python, bibliothèque standard uniquement)
       ├─ serveur http://localhost:3000
       │    /              menu (dossier web/)
       │    /games/...     fichiers des jeux (jeux web)
       │    /api/games     liste des jeux (info.json)
       │    /api/launch    lance un jeu      { "id": "tempoctopus" }
       │    /api/quit      arrête le jeu en cours
       │    /api/status    jeu en cours, raison du dernier retour
       ├─ surveillance (Windows) : joystick maintenu, inactivité, fin du .exe
       └─ Chrome / Edge en mode kiosque sur le menu
```

| Fichier              | Rôle |
|----------------------|------|
| `launcher.py`        | serveur, lancement des jeux, surveillance, téléchargement des jeux |
| `web/index.html`, `web/style.css`, `web/app.js` | le menu |
| `web/table.js`       | lecture de la table dans le navigateur (Gamepad API + clavier de secours) |
| `games/`             | un dossier par jeu |
| `lancer.bat`, `installer-jeux.bat` | raccourcis pour la table |

Polices Archivo Black et Outfit (SIL Open Font License), couleurs du site TempOctopus.

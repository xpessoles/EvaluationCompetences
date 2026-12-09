# Parsing Windows

Ce dossier contient une commande PowerShell unique pour traiter les scans PDF A3 sous Windows.

## Installation

Depuis PowerShell :

```powershell
Set-Location "C:\GitHub\EvaluationCompetences\Correction_DOC\03_parsing_win"
.\setup.ps1
```

## Utilisation

Placez les fichiers PDF sources dans le dossier d'entrée, puis :

```powershell
.\run.ps1 -InputDirectory "C:\chemin\des\scans"
```

Les résultats sont créés dans `C:\chemin\des\scans\output` :

- un PDF final par étudiant ;
- aucun dossier ou fichier intermédiaire n'est conservé dans le dossier de sortie.

Dans chaque PDF étudiant, les pages 2, 3, 6, 7, 10, 11, etc. sont tournées de 180° selon le motif `2+4i` et `3+4i`.

Pour choisir un autre dossier de sortie :

```powershell
.\run.ps1 -InputDirectory "C:\scans" -OutputDirectory "C:\resultats" -Dpi 300
```

La résolution de décodage peut être ajustée avec `-Dpi`.

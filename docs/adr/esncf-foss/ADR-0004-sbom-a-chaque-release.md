---
adr: ADR-0004
slug: sbom-a-chaque-release
title: Chaque release d'un projet publié porte son SBOM et sa provenance
status: accepted
revision: 1
date: 2026-12-09
authors: [Tristan Rivoallan]
supersedes: []
check: # vide : la vérification est suivie dans l'issue #89
instructions:
  - Génère le SBOM dans le workflow qui publie la release, dans le format que déclare `esncf-foss.sbom.format`, et joins-le à la release GitHub sous le nom `<projet>-<version>.sbom.<extension>`. Ne le génère jamais à la main ni depuis un poste de travail.
  - Atteste la provenance de chaque release dans ce même workflow, au niveau que déclare `esncf-foss.provenance.build_level`. Ne publie jamais une release sans l'un de ces deux artefacts.
  - Ne modifie ni ne supprime le SBOM d'une release publiée : si une erreur le justifie, publie une nouvelle version.
traits:
  esncf-foss:
    sbom:
      format: spdx
    provenance:
      build_level: 2
---

# Chaque release d'un projet publié porte son SBOM et sa provenance

## Status

Accepted

Adoptée le 2026-12-09. Constaté : `sbom.format: spdx` (`.github/workflows/release.yml`, étape « Make and attest an SPDX SBOM per platform » : syft analyse l'image de chaque plateforme, lit les licences des modules Go sur le proxy Go, atteste le SBOM sur l'image avec cosign et le joint à la release sans `--clobber`) ; `provenance.build_level: 2` (étapes « Attester la provenance » : `actions/attest-build-provenance`, signée par Sigstore sur les runners hébergés de GitHub).

**Écarts à porter dans la demande de publication.**

- **Provenance seulement une fois public.** Les étapes d'attestation ne tournent que si le dépôt est public : la précondition de la décision le prévoit.
- **Un SBOM par plateforme.** knock publie une image amd64 et arm64, et joint un SBOM par plateforme, `knock-<version>-linux-<architecture>.sbom.spdx.json`, là où la première consigne nomme un seul fichier. La révision 2 de l'ADR ([gouvernance#124](https://github.com/SNCFdevelopers/gouvernance/issues/124)) prévoit ce cas.
- **Règle 5 presque tenue.** Dans le SBOM de l'image 0.19.0 (amd64), 646 composants sur 708 n'avaient pas d'identifiant de licence SPDX, dont 616 modules Go des binaires embarqués ([#343](https://github.com/SNCFdevelopers/knock/issues/343)). Depuis que syft lit les licences Go sur le proxy et que `pip` est retiré de l'image, il en reste 5, mesurés sur l'image `main` du 2026-12-19 (amd64) et listés dans le résumé du job de chaque release :
  - `github.com/regclient/regclient` `v0.11.6+dirty` (dans `regctl`) : le proxy Go ne sert pas une version `+dirty` ; le dépôt est sous Apache-2.0 au tag `v0.11.6`.
  - `github.com/alibabacloud-go/cr-20160607` `v1.0.1` (dans `cosign`) : l'archive du module publiée sur le proxy ne contient aucun fichier de licence ; le dépôt amont déclare Apache-2.0 sur sa branche principale.
  - `python` : l'interpréteur de l'image de base, sous PSF-2.0, que syft ne rattache à aucune licence.
  - `.python-rundeps` : un paquet virtuel Alpine de l'image de base, sans contenu propre.
  - l'image `ghcr.io/sncfdevelopers/knock` elle-même, sous Apache-2.0 comme le dépôt.
  La révision 2 de l'ADR limite la règle aux composants dont le projet répond.

## Context

**Sans SBOM, personne ne sait ce que contient une release.** Un mois après sa publication, ni l'équipe ni un utilisateur ne peut dire quelles versions de quels composants une release embarque. Quand une vulnérabilité est publiée contre un composant, répondre « sommes-nous concernés ? » demande de reconstruire la release à la main.

**Le SBOM dit ce que contient la release, pas qui l'a construite.** La provenance comble ce manque : elle atteste de quel commit et de quel workflow vient le fichier publié. Sans elle, un jeton volé sur un poste peut publier un paquet qu'aucun commit n'explique. Les deux artefacts se complètent, et cet ADR les traite ensemble au lieu d'ouvrir un ADR dédié à la provenance.

**Deux formats de SBOM, tous deux reconnus.** SPDX et CycloneDX décrivent les mêmes composants et portent les licences sous forme d'identifiants SPDX. Chacun a ses outils, et un projet a souvent déjà l'un des deux dans sa chaîne. Imposer l'un d'eux obligerait des projets à changer d'outil sans gain pour le comité de gouvernance.

**Les référentiels, et ce qu'ils valent.**

- **CRA, règlement (UE) 2024/2847** : obligation légale. Il impose aux fabricants de produits comportant des éléments numériques de documenter les composants du produit dans une nomenclature logicielle. Son application à nos outils publiés relève d'un autre ADR du track et du juridique.
- **ISO/IEC 5962:2021 (SPDX)** : norme. Elle fixe le format SPDX d'échange des composants, des licences et des copyrights.
- **ECMA-424 (CycloneDX)** : norme. Elle fixe le format CycloneDX, centré sur la sécurité de la chaîne d'approvisionnement.
- **ISO/IEC 18974 (OpenChain Security Assurance)** : norme certifiable. Elle demande un processus documenté de gestion des vulnérabilités connues des composants, dont la liste des composants est le point de départ. Cet ADR en est une pièce.
- **SLSA, piste Build** : pratique communautaire. Ses niveaux nomment la force d'une provenance. Niveau 1 : une provenance existe. Niveau 2 : elle est signée et générée par une plateforme de build hébergée. Niveau 3 : la plateforme est durcie.
- **Sigstore** : pratique communautaire. Il signe l'attestation avec un certificat de courte durée lié à l'identité du workflow, sans clé à gérer.

## Decision

Les traits `esncf-foss.sbom.format` et `esncf-foss.provenance.build_level` portent les deux valeurs que le projet déclare. Ils bornent ce que le projet déclare par ailleurs pour ses releases : ils n'en fixent pas la valeur, ils en fixent la limite basse. Les consignes du champ `instructions` portent les règles qu'un agent applique : le corps les nomme sans les répéter.

1. **Chaque release d'un projet publié produit un SBOM**, généré par le workflow qui la publie, depuis les dépendances résolues (première consigne).
2. **Le format est celui du trait `esncf-foss.sbom.format`**, dont les valeurs admises sont `spdx` et `cyclonedx`. Le projet en choisit une et la garde pour toutes ses releases.
3. **Le SBOM est rattaché à la version**, joint à la release GitHub du tag (première consigne). Un SBOM sans version, ou celui de la branche principale, ne compte pas.
4. **Le SBOM est conservé aussi longtemps que la release** (troisième consigne).
5. **Le SBOM liste les licences de chaque composant sous forme d'identifiants SPDX.** Il est la source des licences entrantes que contrôle la règle sur le choix de licence.
6. **Chaque release porte une attestation de provenance** (deuxième consigne), au niveau du trait `esncf-foss.provenance.build_level`, dont la valeur admise est **2 au moins** : la provenance est signée (Sigstore) et générée par la plateforme de build hébergée.
7. **Une provenance que personne ne vérifie ne protège de rien.** Celui qui consomme la release la vérifie, par exemple avec `gh attestation verify <fichier> -R <propriétaire>/<dépôt>`.
8. **Un projet qui ne publie aucune release** (ni paquet, ni image, ni fichier) n'a ni SBOM ni provenance à produire : il statue sur cet ADR par `rejected`, avec ce motif.

**Contrôle.** La vérification à écrire est suivie dans l'issue [#89](https://github.com/SNCFdevelopers/gouvernance/issues/89) ; `check` reste vide d'ici là.

**Précondition du niveau 2 à valider avant que le projet qui importe le track ne statue** : sur GitHub, l'attestation de provenance d'un dépôt privé demande GitHub Enterprise Cloud. Sur les autres plans, elle n'est offerte qu'aux dépôts publics. Un projet hébergé en privé avant sa publication ne peut donc pas atteindre le niveau 2 tant qu'il reste privé : le niveau s'exige à la publication.

## Consequences

### Positive

- Une équipe sait, un mois après une release, quels composants elle contenait, et peut dire si une vulnérabilité la concerne.
- Le choix entre deux formats reconnus évite de changer d'outil.
- Un utilisateur peut vérifier de quel commit et de quel workflow vient ce qu'il installe.
- Les licences des dépendances d'une release se lisent dans un fichier, au lieu de se reconstruire.

### Negative

- Chaque projet ajoute à son workflow de release un outil de génération du SBOM et une étape d'attestation.
- La vérification ne protège que si quelqu'un l'exécute : l'ADR la prescrit mais ne peut pas la contraindre chez les utilisateurs.
- Le niveau 2 dépend de la plateforme : un projet qui quitte GitHub devra réviser sa valeur.
- Deux formats supposent deux familles de checks pour le futur `check`.

### Neutral

- Un projet non publié n'est pas concerné.
- Le niveau 3 de SLSA (plateforme durcie) n'est pas exigé. Une révision pourra le relever.

## Alternatives Considered

### SPDX imposé

C'est la lettre de l'intitulé d'origine de l'issue : un format unique, un seul check. Elle oblige les projets qui produisent déjà du CycloneDX, et leurs outils de scan, à changer de format sans que le comité y gagne : les deux portent les mêmes licences en identifiants SPDX.

### CycloneDX imposé

Un format unique aussi, plus proche des outils de scan de vulnérabilités. Elle contredit la lecture des licences sous forme d'identifiants SPDX que le track fait ailleurs, même si CycloneDX la permet.

### Un ADR de provenance distinct

Il isole chaque règle, mais il sépare deux artefacts qui se produisent dans la même étape de release et qui se vérifient ensemble. Écartée au profit d'un ADR unique à deux traits.

### Niveau 1 de SLSA seulement

Une provenance non signée est facile à produire, mais elle protège des erreurs, pas d'une altération après la construction. Le niveau 2 coûte presque autant sur GitHub, avec la signature Sigstore.

### SBOM fourni à la demande

Le projet le génère quand le comité le demande. Elle évite l'étape de release, mais l'état d'une release passée ne se reconstruit pas : le SBOM d'aujourd'hui n'est pas celui du jour de la release.

## References

- Règlement (UE) 2024/2847 (Cyber Resilience Act), obligation légale.
- ISO/IEC 5962:2021, [SPDX](https://spdx.dev/), norme.
- ECMA-424, [CycloneDX](https://cyclonedx.org/), norme.
- ISO/IEC 18974:2023, [OpenChain Security Assurance](https://openchainproject.org/), norme certifiable.
- [SLSA](https://slsa.dev/), piste Build, v1.1, pratique communautaire.
- [Sigstore](https://www.sigstore.dev/), pratique communautaire.
- [SPDX license list](https://spdx.org/licenses/).
- Issue [#7](https://github.com/SNCFdevelopers/gouvernance/issues/7).

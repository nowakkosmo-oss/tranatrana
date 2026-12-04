# Sensor data for Machine Doctor

We use the **FEMTO / PRONOSTIA** bearing dataset (IEEE PHM 2012 challenge): real vibration measurements from bearings run until failure in a lab.

## Shortlist

Catalogue IDs refer to `data/Fixathon_2026_Verified_Datasets_v03.csv`.

| | FEMTO / PRONOSTIA (chosen) | XJTU-SY | Paderborn, variable load |
|---|---|---|---|
| Catalogue ID | `DS-NASA-FEMTO` | `DS-XJTU-SY` | `DS-PADERBORN-VARIABLE-RUNS` |
| Measures | Vibration in two directions, until failure | Vibration in two directions, until failure | Bearing runs to failure, varying speed and load |
| Bearings | 17, three operating conditions | 15, three operating conditions | 17 |
| Format | One CSV per recording | One CSV per recording | ZIP files per bearing |
| Sampling | 25.6 kHz, 0.1 s every 10 s | 25.6 kHz, 1.28 s every minute | In the dataset's PDF, not checked |
| Size | 18–224 MB per bearing | Not verified | 152 GB in total, smallest bearing 966 MB |
| Terms | Public, citation requested, no formal licence | Public for validating algorithms, citation requested, no formal licence | CC BY 4.0 |
| Download | Per bearing, from a GitHub mirror | Google Drive, Dropbox, MEGA and others | Per bearing, from [Zenodo](https://zenodo.org/records/10868257) |

We chose FEMTO because single bearings can be downloaded in a small size.

Not shortlisted:

- **NASA IMS bearings:** about 1 GB in one archive, which we could not open remotely as a ZIP file.
- **Paderborn Bearing DataCenter:** has no complete lifetimes, so it cannot be used to estimate remaining life.

## Source and terms

- **Download:** <https://github.com/wkzs111/phm-ieee-2012-data-challenge-dataset>, commit `577c77f`. This is an unofficial mirror. The NASA link in the catalogue returned `403 AccessDenied` on 2026-12-03.
- **Terms:** the organisers' PDF, included in the mirror, says the datasets are "being made publicly available" and asks publications to cite the paper below. It names no formal licence, so check with FEMTO-ST before commercial use or redistribution.
- **Citation:** P. Nectoux, R. Gouriveau, K. Medjaher, E. Ramasso, B. Morello, N. Zerhouni, C. Varnier. *PRONOSTIA: An Experimental Platform for Bearings Accelerated Life Test.* IEEE International Conference on Prognostics and Health Management, Denver, CO, USA, 2012.

## Download

Run from the repository root. Only the bearing you name is downloaded, into `data/raw/`, which git ignores.

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/wkzs111/phm-ieee-2012-data-challenge-dataset data/raw/femto
git -C data/raw/femto sparse-checkout set Learning_set/Bearing1_2
```

To add the other two bearings (419 MB on disk):

```bash
git -C data/raw/femto sparse-checkout add Learning_set/Bearing1_1 Full_Test_Set/Bearing1_3
```

## Which bearing is used for what

All three ran at 1800 rpm and 4000 N.

| Bearing | Role | Recordings | Size |
|---|---|---|---|
| `Learning_set/Bearing1_2` | Tuning | 871 (2.4 h) | 71 MB |
| `Learning_set/Bearing1_1` | Tuning | 2803 (7.8 h) | 224 MB |
| `Full_Test_Set/Bearing1_3` | **Held out** | 2375 (6.6 h) | 195 MB |

`Bearing1_3` was analysed only after the method and its settings were committed, see [results.md](results.md). It has now been seen, so a changed method needs a new held-out bearing.

## File format

Each `acc_NNNNN.csv` file is one 0.1 s recording with 2560 rows and no header. Some bearings may use `;` instead of `,` as separator.

| Column | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Content | Hour | Minute | Second | Microsecond | Horizontal acceleration (g) | Vertical acceleration (g) |

**End of life** is defined by the organisers as the vibration amplitude exceeding 20 g, when the test was stopped for safety. It is a test limit, not necessarily the moment a bearing in a factory would stop working.

## What we have checked

**`Bearing1_2`, every file:** 871 recordings with no missing numbers, all 2560 × 6, no empty values, and exactly 10 s between recordings. Average RMS vibration rose from 0.42 g (horizontal) and 0.48 g (vertical) in the first 5 minutes to 1.89 g and 3.27 g in the last five recordings.

**`Bearing1_1`, every file:** 2803 recordings. Horizontal RMS rises gradually, from about 0.3 g to over 5 g. Recordings 2121 and 2122 have a wrong clock time, but their vibration values fit their neighbours. We therefore calculate time from the file number, 10 s per recording.

**`Bearing1_3`:** 2375 recordings match the organisers' figures (1802 recordings plus 5730 s of remaining life).

## Limitations

- The tests are accelerated: the bearings failed within hours, not years. Times from this data cannot be transferred to a real machine.
- Bearings fail differently. `Bearing1_1` gives a long warning, while `Bearing1_2` changes little until close to the end. Remaining life cannot always be estimated.
- Three bearings at one operating condition are too few to claim general accuracy.
- Results need field validation before operational use.

# Pomiary modeli

## maya-bielik-1.5b — 2026-10-07 23:19

Maszyna: laptop z Intel Whiskey Lake (4 rdzenie), 15 GB RAM, Fedora, CPU only. RSS ollama + runner: **1923 MB**. MemAvailable przed/po: 1973 / 2035 MB.

| próba | TTFT [s] | tok/s | tokeny wyj. | tokeny wej. |
|---|---|---|---|---|
| zimny start | 0.9 | 9.2 | 8 | 18 |
| krótki #1 | 0.9 | 7.3 | 72 | 24 |
| krótki #2 | 0.1 | 8.5 | 36 | 24 |
| średni #1 | 1.2 | 8.6 | 104 | 38 |
| średni #2 | 0.1 | 8.5 | 61 | 38 |
| długi #1 | 1.4 | 8.3 | 256 | 41 |
| długi #2 | 0.2 | 7.1 | 256 | 41 |

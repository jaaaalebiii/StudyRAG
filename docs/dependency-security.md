# Dependency security

`requirements.txt` applies `constraints-security.txt`. The optional `requirements-experiments.txt` includes `requirements.txt` and inherits the same floors. The constraints limit versions when a dependency is selected. They do not install additional packages.

| Dependency | Why it is installed | Minimum |
| --- | --- | --- |
| certifi | HTTP clients used by the backend | 2026.10.19, the [maintainer's recommended release](https://github.com/certifi/python-certifi/security/advisories/GHSA-6q48-6c7w-9gw2) |
| filelock | Hugging Face Hub via Chroma tokenizers | 4.2.1 |
| oauthlib | requests-oauthlib via Chroma's Kubernetes dependency | 4.0.1 |
| opentelemetry-api | Chroma telemetry dependencies | 1.45.2, allowing the resolver to keep the remaining OpenTelemetry packages aligned |
| pyasn1 | pyasn1-modules via Google authentication | 0.6.5 |

Python 3.11.9 seeds pip 24.0 and setuptools 65.5.0 in a new environment. Upgrade both as shown in the README before installing the application. For optional experiments, use a separate environment.

```powershell
python -m venv ..\studyrag-experiments
..\studyrag-experiments\Scripts\python.exe -m pip install --upgrade "pip>=26.2" "setuptools>=84.1.0"
..\studyrag-experiments\Scripts\python.exe -m pip install -r requirements-experiments.txt
```

Run the auditor from a separate environment. Point it at the installed packages for each target. Change the path if you chose a different environment name.

```powershell
python -m venv ..\studyrag-audit
..\studyrag-audit\Scripts\python.exe -m pip install --upgrade "pip>=26.2" "setuptools>=84.1.0"
..\studyrag-audit\Scripts\python.exe -m pip install pip-audit
.\.venv\Scripts\python.exe -m pip check
..\studyrag-audit\Scripts\python.exe -m pip_audit --path .venv\Lib\site-packages
# If you installed the experiments environment
..\studyrag-experiments\Scripts\python.exe -m pip check
..\studyrag-audit\Scripts\python.exe -m pip_audit --path ..\studyrag-experiments\Lib\site-packages
```

From `frontend`, run `npm audit` and `npm audit --omit=dev` after `npm ci`. The two math dependency overrides use the direct KaTeX spec because the published math packages' original ranges select releases affected by [GHSA-238p-pmpm-9mq7](https://github.com/KaTeX/KaTeX/security/advisories/GHSA-238p-pmpm-9mq7). Revisit the overrides when both parent paths support patched KaTeX releases.

## Open Chroma advisories

As of December 2, 2026, the advisory records include Chroma 1.5.9 and list no fixed release. StudyRAG uses an embedded `PersistentClient`, starts no standalone Chroma HTTP server, and documents a loopback-only FastAPI launch. Its collection name is fixed. It passes locally managed collection calls and app-generated embedding vectors to Chroma. FastAPI accepts study inputs such as PDFs and questions without exposing the Chroma collection configuration or tenant authorization APIs.

| Advisory | Assessment for the documented setup |
| --- | --- |
| [PYSEC-2026-311](https://osv.dev/vulnerability/PYSEC-2026-311) | The affected Chroma HTTP collection-creation path is absent. StudyRAG does not accept embedding-function configuration from requests. |
| [PYSEC-2026-3813](https://osv.dev/vulnerability/PYSEC-2026-3813) | The reported cross-tenant collection access requires a Chroma service with separate tenant identities. StudyRAG uses one embedded collection and has no Chroma HTTP tenant interface. |
| [PYSEC-2026-3814](https://osv.dev/vulnerability/PYSEC-2026-3814) | StudyRAG does not expose Chroma's collection-configuration update path. Document ingestion updates records and passes explicit embedding vectors. |
| [PYSEC-2026-3815](https://osv.dev/vulnerability/PYSEC-2026-3815) | The affected Chroma RBAC provider is outside the documented embedded flow. StudyRAG does not configure that provider or expose its tenant permissions. |

These assessments come from reviewing the application call paths. The installed package is still affected and audit findings remain open. Keep the documented local deployment. Track the linked advisories and [Chroma releases](https://github.com/chroma-core/chroma/releases). When a fix ships, verify the release on PyPI, rerun both audits and test persistence with disposable data before updating.

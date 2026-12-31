# PDF containment (Watchtower, 2026-12-31)

**HOLD for deployment. Scoped containment tests pass; the upstream vulnerability is not eliminated.** This candidate extends PR #9 without modifying its requirements pins. Public pypdf 7.4.2 is still the latest published release as checked on 2026-12-31, and remains affected by CVE-2026-156183 / GHSA-vqxw-h576-rg95. Do not accept untrusted PDFs through the existing unguarded installation. Do not merge or deploy this candidate until independent review, clean exact-lock regression, and deployment-environment containment qualification.

## Threat model and boundary

The residual defect can cause runaway parser allocations. Returning fewer characters or checking only input size does not solve it. Application-side PDF ingestion now sends each PDF to a fixed, isolated Python worker; no in-process parser fallback is allowed. The child cannot open the PDF until its guard has been established. The parent uses the actual base interpreter with isolated mode, no site startup, an explicit trusted purelib path after admission, and a minimal inherited environment. Parser failures are unavailable input, not synthetic success.

| Control | Enforcement |
|---|---|
| Windows x64 | Native unnamed Job Object: 128 MiB process **and aggregate commit** limit, active-process count 1 (no descendants), kill-on-close. Parent checks limits and exact membership before gate; child independently verifies limits. No breakaway flags. |
| Linux x86_64 | Hard 128 MiB address-space limit, CPU 6 seconds, no core dumps, seccomp with ABI check denies process creation, exec, process-group changes and subsequent limit changes; no_new_privs; parent-death signal kills worker. Unsupported ABIs or disabled controls fail closed. |
| Deadline | 8 seconds monotonic budget including launch/admission, followed by bounded cleanup; timeout terminates Job/process group and checks original process is reaped. If recovery cannot be verified, further work is held, including the process-wide lock. |
| Concurrency | One per application process and per shared OS temp namespace via nonblocking thread + OS file locks. A busy or inaccessible guard rejects instead of building an unbounded queue. Isolated temp namespaces/containers are separate instances, not a fleet-wide rate limit. |
| Bounds | Max input 8 MiB, 250 pages, 12,000 text characters; 192 KiB bounded transport. Encrypted PDFs rejected. No parser stderr returned, logged or passed to parent. These are secondary bounds, not memory enforcement. |

This is resource containment, not a complete untrusted-code sandbox or a general tenant isolation solution. The worker runs under the application identity; no arbitrary execution authority is claimed. A repeated attacker can occupy an admitted slot up to the deadline; deployment still needs appropriate ingress limits and per-instance resource budgeting. Windows memory limits apply to committed memory; Linux RLIMIT_AS applies to address space, not measured physical RSS. The Windows process guard is tested natively on Strawman1. Linux x86_64 guard is tested against the same source bytes in a separate cloud environment. Actual Docker/service deployment is untested. No support is claimed for other architectures or operating systems.

## Source evidence

- NVD: https://nvd.nist.gov/vuln/detail/CVE-2026-156183
- GitHub advisory (unreviewed high): https://github.com/advisories/GHSA-vqxw-h576-rg95
- Existing partial upstream fixes: https://github.com/advisories/GHSA-vxwm-8m4v-3m2w and https://github.com/py-pdf/pypdf/security/advisories/GHSA-rvrg-hgq3-7xhv
- Residual upstream follow-up: https://github.com/py-pdf/pypdf/pull/4676 and https://github.com/py-pdf/pypdf/commit/2550097432a05e044155ddc3be1266c6b3e181a3
- Official PyPI 7.4.2 wheel SHA-256: 50c057d2928b337757944aff50d9da4f72666381f9f94f3684f490f1380bd3f7. Verified separately on both Windows and Linux before use.
- Dependabot API returned HTTP 403 ("Dependabot alerts are disabled"); identifiers unavailable, not a clean bill of health.
- Prior PR #9 head 9678f36892a474b63d1f7f38be69522aafbf5a1f, base b26aaa065d7b6e79e9bcdd1b723e74469aee99be. Pins remain 7.4.2; main remains unchanged.

## Verification

Synthetic fixtures only; no exploit PDFs or customer data. The focused candidate controls deliberately test benign extraction and exact provenance, invalid and oversized rejection, memory allocation denial, actual process reaping, subprocess denial, bounded transport, thread/inter-process contention, a Windows guard-assignment failure, and Linux limit-change and supervisor-death behavior.

- Windows 3.11.15: `python -B -m pytest tests/test_pdf_dependency.py tests/test_pdf_containment.py -q -p no:cacheprovider -p pytest_asyncio.plugin` with autoload disabled and exact candidate wheel ahead of borrowed existing development dependencies: 13 passed, 2 Linux-only skipped, exit 0. Focused Ruff and MyPy exit 0; diff check exit 0.
- Linux x86_64 Python 3.12.16: copied exact 3 source/test files (SHA-256 verified), extracted unchanged two-page fixture helper from test_pdf_dependency.py; isolated official wheel and pytest, no application/full lock install. `python -B -m pytest tests/test_pdf_containment.py -q -p no:cacheprovider`: 11 passed, 1 Windows-only skipped, exit 0. Ruff repository rule set E4,E7,E9,F and MyPy target Python 3.11/linux: exit 0. No hosted CI run.
- Source SHA-256: parent 5a3c4e4fe1aff873da973e22c2f8a7337e766fcab95dee01ca1a4e856fd40933; worker 1b5d1a0c43f77fe9c97ab52f4cf4119ae6dc14ede7d2e99bf33447f813304063; tests d4dacd7e8a6b98a8d3e9ffdce335dc7f752ab31a5943b2218ebd34a0f8750966.
- Full exact requirements.lock install offline failed exit 1: required cached versions including altair 6.2.2 were missing. Full suite and production deployment are not qualified. Windows lockfile checkout SHA-256 be856c554b097c1ea2029c636ac4d6bcf3f50d1888649e4ee11ff54604025cc9 (preserved).

## Next gate

Independent QA must challenge guard enforcement, error paths and cross-process concurrency. Qualify exact clean-lock full suite on a quiet isolated host and repeat safe synthetic controls in the actual deployment runtime. Track a published upstream release incorporating the official remediation and upgrade to it with provenance. Never describe containment as CVE elimination. No production deploy, no paid inference, no hosted CI trigger. Rollback only in review branch; do not reinstate unguarded untrusted parsing in production.

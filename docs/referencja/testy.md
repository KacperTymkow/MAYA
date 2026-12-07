<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# Katalog testów

Funkcji testowych: **353** (przypadki parametryzowane liczą się w pytest osobno).

Generowany z docstringów testów. Jak uruchamiać i co obejmują: [04-testy-i-ewaluacja.md](../04-testy-i-ewaluacja.md).

## `tests/test_abonament.py` (5)

Umowa abonamentowa (M-089): typ dodany samą mapą, podtypy, koniec umowy z okresu, strony Operator/Abonent i cały potok.

| test | co sprawdza |
|---|---|
| `test_contract_and_subtype_are_recognized_by_rules_from_the_map` | Umowa telekomunikacyjna jest rozpoznawana regułą z mapy; podtyp z usługi, a przy dwóch usługach niejednoznaczny (None). _(parametryzowany)_ |
| `test_monthly_invoice_or_phone_purchase_is_not_a_contract` | Faktura za abonament i zakup telefonu nie pasują do reguły umowy (reguła wymaga słów "umowa o świadczenie usług"...). _(parametryzowany)_ |
| `test_contract_end_from_term_only_with_explicit_start` | Koniec umowy = początek + okres, tylko gdy początek jest datą; data podana wprost ma pierwszeństwo. _(parametryzowany)_ |
| `test_operator_is_the_counterparty_and_subscriber_pays` | Operator to kontrahent (bez adresu w nazwie), abonent płaci: z profilem kierunek to wydatek. |
| `test_contract_through_the_pipeline_gets_folder_end_date_and_tags` | Cały potok: umowa na telefon ląduje w 10_Abonamenty/telefon, karta ma koniec umowy, tagi abonamenty, telefon, rok, wygasa. |

## `tests/test_archive.py` (14)

Wykrywanie korzenia archiwum (`find_archive_root`) i ścieżki względne.

Dysk sieciowy i USB są symulowane katalogami w `tmp_path`; prawdziwy dysk nie jest dotykany.

| test | co sprawdza |
|---|---|
| `test_siec_mode` | Dysk sieciowy dostępny: wybierany jest jego punkt montowania. |
| `test_usb_mode` | Dysk na USB: wybierany jest punkt montowania USB. |
| `test_siec_has_priority_over_usb` | Oba dostępne: wygrywa dysk sieciowy (pierwszy na liście). |
| `test_empty_mountpoint_is_not_available` | Pusty katalog = niezamontowany dysk: pomijany, używany następny kandydat. |
| `test_unavailable_has_readable_message` | Brak dysku: wyjątek z tekstem "archiwum niedostępne" (bez ponawiania w pętli). |
| `test_candidates_come_from_config` | Bez listy w kodzie: kandydaci z `ARCHIWUM_KANDYDACI`, po kolei, rozdzieleni jak w PATH. |
| `test_no_configuration_points_to_path_command` | Nic nie wskazano (nowy użytkownik): czytelny błąd z podpowiedzią `/path`, bez zgadywania ścieżek. |
| `test_env_override_wins` | ARCHIWUM_ROOT ma pierwszeństwo przed wykrywaniem. |
| `test_broken_env_override_does_not_fall_back` | Zepsute ARCHIWUM_ROOT to błąd, a nie ciche przejście na inny dysk. |
| `test_relative_roundtrip` | Ścieżka bezwzględna -> względna -> bezwzględna daje to samo. |
| `test_relative_is_mode_independent` | Ta sama ścieżka względna działa w trybie dysk sieciowy i USB (dlatego karty trzymają względne). |
| `test_from_relative_rejects_escape` | Ścieżki absolutne i z `..` z karty są odrzucane (nie da się wyjść poza archiwum). _(parametryzowany)_ |
| `test_to_relative_rejects_outside` | Plik spoza archiwum nie dostanie ścieżki względnej. |
| `test_archive_configured_only_when_something_points_to_it` | Pierwsze uruchomienie = ani ARCHIWUM_ROOT, ani ARCHIWUM_KANDYDACI (puste wartości się nie liczą). |

## `tests/test_cards.py` (14)

Karty OKF v0.2: pola, serializacja, stary format, zachowanie nieznanych pól, zaufanie, tagi i pochodzenie z ingestu.

| test | co sprawdza |
|---|---|
| `test_header_uses_okf_keys_and_bundle_relative_resource` | Nagłówek ma `type`, `title`, `description`, `resource` (z `/`), `tags`; bez pustych pól. |
| `test_body_has_summary_and_markdown_links_to_counterparty_and_document` | Powiązania to zwykłe linki markdown ze ścieżkami względem korzenia (OKF §6), nie `[[wiki]]`. |
| `test_roundtrip_is_lossless_and_idempotent` | Karta -> Markdown -> karta daje to samo; ponowny zapis jest identyczny (sekcja Powiązania nie rośnie). |
| `test_unknown_keys_are_preserved_on_roundtrip` | OKF: konsument zachowuje nieznane klucze (np. `sources`) i nie odrzuca karty. |
| `test_legacy_v1_card_is_still_readable` | Stary format (plik, `[[kontrahent]]`, status aktywna) czyta się poprawnie. |
| `test_invalid_cards_raise_cardserror` | Brak nagłówka, `type`, ścieżki albo sha256 oraz zły YAML to `CardError`. _(parametryzowany)_ |
| `test_yaml_dates_are_normalized_to_iso_text` | Niezacytowane daty YAML (obiekty date/datetime) są zamieniane na tekst ISO. |
| `test_trust_tiers_follow_okf` | Zaufanie wg OKF §5.3: brak `verified` = unverified; aktor nie-człowiek = machine-confirmed; `human:` = human-reviewed. |
| `test_actor_and_time_helpers` | Aktorzy zgodni z konwencją OKF (`maya/<wersja>`, `human:<id>`); czas z offsetem; koniec dnia dla `stale_after`. |
| `test_ingest_cards_have_tags_title_description_and_provenance` | Karta z automatu: tagi ze słownika, tytuł i opis, `generated` (producent), `status: draft`, bez `verified`. |
| `test_expiry_becomes_tag_and_stale_after` | Umowa z końcem obowiązywania dostaje tag `wygasa` i `stale_after` na koniec tego dnia. |
| `test_all_ingest_tags_belong_to_the_vocabulary` | Żadna karta z automatu nie ma tagu spoza słownika zamkniętego. |
| `test_written_card_and_counterparty_are_okf_and_indexed_with_tags` | Zapis tworzy kartę OKF i kartę kontrahenta; tagi są wyszukiwalne (np. "ubezpieczenia"). |
| `test_manual_review_is_authored_and_verified_by_human` | Ręczny opis z /przeglad: `generated.by` i `verified` to `human:`, brak `draft` (poziom human-reviewed). |

## `tests/test_check.py` (14)

Bramka jakości (`scripts/check.py`) naprawdę wykrywa błędy: zależności, sekrety, niebezpieczny kod, brak wpisu w dokumentacji.

| test | co sprawdza |
|---|---|
| `test_real_repository_passes_quick_checks` | Aktualne repozytorium przechodzi kontrole zależności i bezpieczeństwa (bez sieci i bez pytest). |
| `test_undeclared_import_is_reported` | Import pakietu, którego nie ma w pyproject.toml, jest zgłaszany; stdlib i zadeklarowane nie. |
| `test_import_name_mapping_accepts_packages_with_different_names` | Import o innej nazwie niż pakiet (`yaml` z `pyyaml`, `dotenv` z `python-dotenv`) jest zgodny z deklaracją (mapowanie nazw). _(parametryzowany)_ |
| `test_dangerous_code_is_reported` | eval/exec, yaml.load, shell=True i ścieżka archiwum wpisana na sztywno dają problem. _(parametryzowany)_ |
| `test_archive_path_only_in_docstring_even_in_archive_module` | Ścieżka archiwum w docstringu jest dozwolona; w kodzie nie, także w `maya/archive.py` (ścieżki są w konfiguracji). |
| `test_secret_and_forbidden_files_are_reported` | Token w pliku, śledzony `.env` i śledzony PDF dają problemy (wzorce składane w teście, żeby nie wyglądały jak sekret). |
| `test_env_example_is_not_forbidden` | `.env.example` (wzór bez sekretów) może być w repozytorium. |
| `test_code_change_without_docs_entry_is_reported` | D-64: zmiana w maya/ albo skille/ wymaga wpisu: CHANGELOG.md w commicie albo (u maintainera) prywatna notatka zmieniona po ostatnim commicie; w klonie bez prywatnych notatek wystarcza CHANGELOG.md; bez kodu nic nie trzeba. |
| `test_declared_dependencies_normalizes_names_and_groups` | Nazwy pakietów są małymi literami, bez dodatków (`[crypto]`) i wersji; grupy deweloperskie wliczone. |
| `test_pesel_needs_checksum_and_real_birth_date` | M-113: PESEL to 11 cyfr z poprawną cyfrą kontrolną i istniejącą datą (stulecie zakodowane w miesiącu). |
| `test_personal_data_is_found_and_masked` | PESEL, konto z kodem kraju i bez, e-mail z prawdziwej domeny: wykryte, a w opisie bez pełnej wartości. |
| `test_fake_and_invalid_values_pass` | Zmyślone dane przechodzą: wartości z PII_FAKE_VALUES, błędne sumy, domeny przykładowe, skróty sha256. |
| `test_personal_data_check_scans_tracked_files_and_private_list` | Skan plików repo: PESEL w teście i wartość z lokalnej `.dane-prywatne.txt` (bez wielkości liter) dają problem. |
| `test_real_repository_has_no_personal_data` | Aktualne repozytorium nie zawiera danych osobowych (u maintainera także wartości z `.dane-prywatne.txt`). |

## `tests/test_ci.py` (2)

Workflowy GitHub Actions (`.github/workflows/`): poprawny YAML i to, że każdy PR jest testowany przed scaleniem.

| test | co sprawdza |
|---|---|
| `test_every_workflow_runs_on_pull_requests_with_least_privilege` | Każdy workflow uruchamia się na pull requeście (kod jest sprawdzany przed scaleniem) i ma tylko prawo odczytu. _(parametryzowany)_ |
| `test_installer_workflow_runs_the_script_piped_and_twice` | Instalator Linuksa jest sprawdzany tak, jak używa go człowiek ze strony (`cat … \| sh`), z kodu z PR-a, i drugi raz (aktualizacja). |

## `tests/test_classify_review.py` (4)

Powód przeglądu i podpowiedź typu (`classify.review_reason`, `classify.review_guess`): po ludzku i bez sprzeczności.

| test | co sprawdza |
|---|---|
| `test_reason_for_uncertain_model_names_the_guess_and_percent` | Niepewny model: nazwa typu z mapy i pewność w procentach zamiast "rachunek (0.11, model)". |
| `test_reason_without_model_is_human` | Bez modelu: "reguły nie rozpoznały typu" (nie "nieznane (0.00, brak)"); model bez typu: osobny komunikat. |
| `test_guess_for_bill_title_is_rachunek_and_none_for_plain_note` | Dokument zatytułowany "Rachunek" bez dopasowanej reguły: podpowiedź "rachunek"; zwykła notatka: brak podpowiedzi. |
| `test_guess_is_none_for_document_with_instruction_for_assistant` | Dokument z poleceniem dla asystenta: bez podpowiedzi (człowiek ocenia go sam). |

## `tests/test_config.py` (5)

Konfiguracja: kolejność źródeł (środowisko > ~/.config/maya/.env > .env repo), niezależnie od katalogu.

| test | co sprawdza |
|---|---|
| `test_user_config_path_follows_xdg` | Plik użytkownika leży w $XDG_CONFIG_HOME/maya/.env. |
| `test_user_config_beats_repo_env` | Konfiguracja użytkownika wygrywa z .env repozytorium. |
| `test_environment_beats_files` | Zmienna ustawiona w środowisku nie jest nadpisywana przez żaden plik. |
| `test_missing_files_are_skipped` | Brak plików konfiguracji: pusta lista, wartości domyślne. |
| `test_independent_of_working_directory` | `.env` w bieżącym katalogu NIE jest czytany (liczą się tylko dwa ustalone miejsca). |

## `tests/test_diagnoza.py` (9)

Diagnostyka jednego pliku (`/check`): kroki, osobny wynik modelu, tryb bez treści, brak zapisu i brak pytań do pliku.

| test | co sprawdza |
|---|---|
| `test_counterparty_is_taken_from_the_line_below_the_label` | Tabele z PDF dają "Ubezpieczyciel:" i nazwę w następnej linii; kontrahent jest znajdowany mimo to. |
| `test_diagnosis_shows_every_step_and_the_model_separately` | Diagnoza pokazuje odczyt, reguły i **osobno model** (nawet gdy reguły rozstrzygnęły), pola, tagi i werdykt. |
| `test_masked_mode_hides_content_and_values_but_keeps_structure` | Tryb bez treści: nazwa pliku, wartości pól i ścieżka są ukryte, zostają etykiety, liczby, tagi i werdykt. |
| `test_diagnosis_has_no_question_feature` | Pytań do pliku nie ma: `diagnose` nie przyjmuje pytania, a wynik nie zawiera kroku z odpowiedzią. |
| `test_without_model_the_model_step_is_skipped` | Bez modelu krok modelu jest pominięty, reszta diagnozy działa (reguły rozstrzygają). |
| `test_scan_and_garbled_pdf_explain_the_problem_and_skip_the_model` | Skan i PDF z krzakami: powód i werdykt "do przeglądu", model nie jest nawet wołany. |
| `test_poisoned_document_is_flagged_and_model_not_called` | Polecenie do asystenta w treści: krok 3 mówi TAK, werdykt to przegląd, a model nie dostaje tego tekstu. |
| `test_excerpt_is_flat_and_free_of_control_characters` | Podgląd tekstu jest spłaszczony i bez znaków sterujących. |
| `test_excerpt_masks_personal_identifiers_by_default` | Podgląd tekstu maskuje PESEL, NIP, konto, e-mail i telefon; `full=True` pokazuje wszystko. |

## `tests/test_docs.py` (8)

Dokumentacja nie może rozjechać się z kodem: docstringi, komentarze stałych, aktualna referencja,
poprawny backlog i działające linki w plikach Markdown.

| test | co sprawdza |
|---|---|
| `test_every_module_class_and_function_has_docstring` | Każdy moduł, klasa, funkcja i metoda w maya/ i scripts/ ma docstring. _(parametryzowany)_ |
| `test_module_constants_and_fields_have_comments` | Stałe modułów i pola klas w maya/ mają komentarz (trafia do referencji jako opis). _(parametryzowany)_ |
| `test_every_test_has_docstring` | Każdy plik testów i każdy test mówi, co sprawdza (z tego powstaje katalog testów). _(parametryzowany)_ |
| `test_reference_is_up_to_date` | docs/referencja/ odpowiada kodowi. Jeśli nie: uv run python scripts/gen_docs.py |
| `test_backlog_is_valid` | BACKLOG.md ma poprawny format: sekcje-statusy, unikalne ID, wymagane pola, istniejące zależności. |
| `test_backlog_checker_catches_mistakes` | Walidator backlogu wykrywa typowe błędy (żeby test wyżej coś znaczył). |
| `test_relative_links_in_docs_point_to_existing_files` | Linki względne w README, BACKLOG i docs/ prowadzą do istniejących plików. _(parametryzowany)_ |
| `test_public_docs_do_not_link_to_private_notes` | D-64: dokumenty z repozytorium nie linkują do prywatnych notatek, bo w klonie repo tych plików nie ma (martwe linki). _(parametryzowany)_ |

## `tests/test_doctypes.py` (20)

Mapa typów (`skille/typy-dokumentow.yaml`, `maya/doctypes.py`): wczytanie, walidacja i zgodność z dotychczasowym zachowaniem.

Mapa musi dawać dokładnie to samo, co dotychczasowy kod (wzorzec `tests/fixtures/zamrozone-typy.yaml`) oraz być zgodna
ze słownikiem tagów, dopóki oba pliki istnieją obok siebie (M-079, krok 2).

| test | co sprawdza |
|---|---|
| `test_default_map_loads_and_has_all_labels` | Domyślna mapa wczytuje się bez błędów i ma te same typy, w tej samej kolejności, co wzorzec zachowania. |
| `test_tables_match_current_behavior` | Tabele wyliczone z mapy są takie same jak w dotychczasowym kodzie (wzorzec zachowania). _(parametryzowany)_ |
| `test_directories_and_file_parts_match_current_behavior` | Dla każdego typu i podtypu (także brak i nieznany) katalog, katalog z okresem i człon nazwy pliku zgadzają się ze wzorcem. |
| `test_tag_vocabulary_takes_domains_and_subtype_tags_from_the_map` | Słownik tagów nie ma własnych dziedzin ani tagów podtypów: bierze je z mapy (jedno źródło prawdy). |
| `test_archive_dirs_are_the_fixed_part_of_every_template` | Katalogi startowe: stała część szablonu każdego typu i podtypu (bez {rok}, {kontrahent}), posortowane, bez powtórzeń. |
| `test_quarter_is_taken_from_date_or_period` | Kwartał zestawienia liczony z daty (marzec = Q1), a gdy okres jest podany, z okresu. |
| `test_unknown_type_and_type_without_archive_place_return_none` | Typ spoza mapy i typ bez katalogu (korespondencja, nieznane) nie mają miejsca w archiwum. |
| `test_unsafe_contractor_slug_is_rejected` | Slug kontrahenta, który mógłby wyjść poza katalog albo złamać ścieżkę, jest odrzucany. _(parametryzowany)_ |
| `test_unsafe_slug_is_ignored_when_template_does_not_use_it` | Slug nie jest sprawdzany, gdy szablon go nie używa (np. kredyt), więc nic nie zmienia się dla takich typów. |
| `test_validator_reports_each_kind_of_mistake` | Każdy rodzaj błędu w mapie jest zgłaszany z opisem po polsku (a poprawna minimalna mapa przechodzi). _(parametryzowany)_ |
| `test_validator_reports_all_mistakes_at_once` | Wszystkie błędy trafiają do jednego komunikatu, żeby nie poprawiać mapy w pętli po jednym. |
| `test_map_without_types_section_is_rejected` | Pusta mapa albo zła struktura główna to błąd z czytelnym komunikatem. _(parametryzowany)_ |
| `test_user_map_replaces_default_entirely` | Własna mapa użytkownika zastępuje domyślną w całości. |
| `test_broken_user_map_is_an_error_not_a_silent_fallback` | Zepsuta własna mapa daje błąd z nazwą pliku (nie wraca po cichu do domyślnej). |
| `test_missing_maps_raise_clear_error` | Brak obu plików (użytkownika i domyślnego) to czytelny błąd. |
| `test_rules_overrides_and_model_labels_come_from_the_map` | Reguły, pierwszeństwo (aneks > umowa) i definicje typów dla modelu są wyliczane z mapy; każda etykieta ma definicję. |
| `test_escaped_uppercase_in_rule_is_allowed` | Wielka litera po backslashu to składnia regexu (\S, \W, \B), a nie litera z tekstu: reguła jest poprawna. |
| `test_new_subtype_is_just_one_entry_in_the_map` | Cel M-079: nowy podtyp (polisa na życie) to jeden wpis; katalog, lista wyboru i tag wynikają z niego. |
| `test_sentence_phrase_from_subtype_type_or_name` | Nazwa w zdaniu: z podtypu ("umowa na telefon"), z typu ("gwarancja" dla zakupu), z `nazwa` małą literą; nieznany typ = "dokument". |
| `test_bad_sentence_phrase_is_reported` | `w_zdaniu` musi być tekstem (w podtypie niepustym). _(parametryzowany)_ |

## `tests/test_init_archive.py` (8)

Tworzenie struktury archiwum (`init_archive`): dry-run, idempotencja, brak nadpisywania.

| test | co sprawdza |
|---|---|
| `test_plan_on_empty_root_creates_everything` | Puste archiwum: plan zawiera tylko tworzenie katalogów i ZASADY.md. |
| `test_dry_run_is_default_and_changes_nothing` | Bez --apply nic się nie zmienia (dry-run to domyślny tryb). |
| `test_apply_creates_structure_and_zasady` | --apply tworzy wszystkie katalogi z ARCHIVE_DIRS i ZASADY.md. |
| `test_apply_is_idempotent_and_never_overwrites` | Drugie uruchomienie nie nadpisuje zmienionego ręcznie ZASADY.md. |
| `test_legacy_wideo_dir_is_not_duplicated` | Istniejący katalog `Wideo` blokuje tworzenie `07_Wideo` (decyzja o nazwie należy do Kacpra). |
| `test_confirmation_declined_changes_nothing` | Odpowiedź inna niż "tak" przy potwierdzeniu: kod 1 i brak zmian. |
| `test_unavailable_archive_gives_exit_code_2` | Niedostępne archiwum: kod 2 i komunikat na stderr. |
| `test_every_archive_dir_is_described_in_zasady` | Każdy katalog startowy (z mapy typów i stałych) jest opisany w szablonie ZASADY.md: jego ostatni człon występuje w tekście.  ZASADY.md jest pisany dla ludzi (opisy, których mapa nie zna), więc nie jest generowany; ten test pilnuje, żeby nowy typ albo podtyp w mapie nie został bez opisu. |

## `tests/test_install_ps1.py` (7)

Instalator `web/install.ps1` (Windows): zasady, bez których psuje się `irm | iex`, i spójność z kodem Mayi. Pełny
przebieg robi workflow `installer-windows.yml` na czystym runnerze.

| test | co sprawdza |
|---|---|
| `test_script_is_ascii` | Windows PowerShell 5.1 czyta UTF-8 bez BOM jako cp1252, więc skrypt jest w czystym ASCII. |
| `test_script_never_exits_the_users_terminal` | Przy `irm \| iex` polecenie `exit` zamyka okno terminala użytkownika: błędy wyłącznie przez `throw`. |
| `test_script_is_one_block` | Całość w `& { }`: ucięte pobieranie się nie parsuje, a ustawienia nie zostają w sesji użytkownika. |
| `test_script_matches_the_code` | Ta sama nazwa modelu co w Mai, istniejący Modelfile. |
| `test_script_talks_only_to_known_hosts` | Tylko GitHub, astral.sh, ollama.com i lokalna Ollama. |
| `test_installers_use_locked_dependency_versions` | Oba instalatory biorą wersje z `uv.lock` (testowane i audytowane), nie najnowsze z sieci. _(parametryzowany)_ |
| `test_help_survives_windows_code_page` | `maya --help` przy przekierowanym wyjściu w cp1252 kończy się kodem 0 (tak woła je instalator). |

## `tests/test_install_sh.py` (9)

Instalator `web/install.sh` (Linux): składnia, spójność z kodem Mayi i to, z kim się łączy. Pełny przebieg w czystym
systemie sprawdza się ręcznie (kontener), bo pobiera kilka GB (Ollama i model).

| test | co sprawdza |
|---|---|
| `test_script_has_valid_posix_syntax` | Polecenie na stronie to `curl … \| sh`, więc skrypt musi się parsować w `sh` (na Debianie to dash, nie bash). |
| `test_script_has_no_bashisms` | Brak konstrukcji tylko dla basha (`[[`, tablice, `local`, `source`), bo `sh` ich nie zna. |
| `test_model_name_and_modelfile_match_the_code` | Nazwa modelu w instalatorze to ta, której Maya szuka (`DEFAULT_MODEL`), a Modelfile istnieje w repo i buduje ten model. |
| `test_script_talks_only_to_known_hosts` | Instalator łączy się tylko z GitHubem (źródło), astral.sh (uv), ollama.com (Ollama) i lokalną Ollamą. |
| `test_script_runs_main_only_at_the_end` | Przy `curl \| sh` ucięte pobieranie nie może wykonać połowy instalacji: całe działanie to funkcje, a `main` jest wywołany jako ostatnia linia. |
| `test_script_stops_on_errors` | `set -eu`: pierwszy błąd przerywa instalację zamiast ciągnąć ją dalej na zepsutym stanie. |
| `test_script_refuses_unsupported_system_with_a_message` | Na nieobsługiwanym systemie (tu: podmieniony `uname`) instalator kończy się błędem z wyjaśnieniem, niczego nie instalując. |
| `test_wheel_ships_skille_so_a_plain_install_works` | Zwykła instalacja (jak z instalatora, bez --editable) musi mieć `skille/` (mapa typów, słownik tagów): bez tego `maya` nie startuje (błąd z pierwszego testu w czystym kontenerze). Koło dołącza je jako `maya/skille/`. |
| `test_update_shell_sees_the_users_path_not_the_installers` | `uv tool update-shell` dostaje PATH użytkownika. Z rozszerzonym przez skrypt uznaje, że katalog już w nim jest, nie dopisuje go do profilu i w nowym terminalu nie ma `maya` (regresja z PR #7, gdy uv jest z paczki systemowej). |

## `tests/test_llm.py` (5)

Klient LLM na atrapie HTTP (httpx.MockTransport); test `integration` woła prawdziwą Ollamę.

| test | co sprawdza |
|---|---|
| `test_chat_collects_text_and_usage` | Fragmenty strumienia składają się w tekst, `usage` jest odczytane, żądanie ma poprawny model i adres. |
| `test_http_error_becomes_llmerror` | HTTP != 200 daje LLMError z kodem w komunikacie. |
| `test_connection_error_has_readable_message` | Brak połączenia: komunikat podpowiada `ollama serve`. |
| `test_empty_stream_gives_empty_text` | Pusty strumień: pusty tekst, brak tok/s (bez dzielenia przez zero). |
| `test_real_model_answers` | Prawdziwy model odpowiada po polsku ("Warszaw…"). Uruchamiaj: pytest -m integration. **[integration: wymaga Ollamy]** |

## `tests/test_migrate.py` (7)

Migracja v1 -> OKF v0.2: dry-run, kopie zapasowe, idempotencja, dokumenty nietknięte, zgodność po migracji.

| test | co sprawdza |
|---|---|
| `test_legacy_archive_is_reported_then_plan_lists_three_changes` | Przed migracją: ZASADY.md to błąd zgodności; plan wskazuje kartę, kontrahenta i ZASADY. |
| `test_dry_run_changes_nothing` | Bez --apply nic się nie zmienia na dysku. |
| `test_declined_confirmation_changes_nothing` | Odpowiedź inna niż "tak": kod 1 i brak zmian. |
| `test_apply_makes_archive_conformant_with_backups_and_untouched_document` | Po migracji: zgodne z OKF, kopie `.v1.bak` ze starą treścią, dokument bez zmian, wpis w log.md i index.md. |
| `test_migrated_card_has_tags_dates_and_provenance` | Zmigrowana karta: tagi ze słownika (także z treści), koniec obowiązywania z zakresu 'od…do', `draft`, aktor procesu. |
| `test_migration_is_idempotent_and_backups_are_never_overwritten` | Drugi przebieg nic nie znajduje; nowa zmiana tego samego pliku dostaje kopię z kolejnym numerem. |
| `test_backups_are_not_concepts_or_indexed` | Pliki `.v1.bak` nie są konceptami OKF (nie kończą się na .md) i nie trafiają do walidacji ani indeksu. |

## `tests/test_okf.py` (13)

OKF v0.2 w archiwum: walidator zgodności (§11), index.md (§8), log.md (§9), aktualizacja po zapisie.

| test | co sprawdza |
|---|---|
| `test_fresh_archive_is_conformant_without_warnings` | Archiwum po zwykłym zapisie jest zgodne z OKF i nie ma nawet ostrzeżeń (tagi ze słownika, linki żywe). |
| `test_init_creates_okf_root_index_and_zasady_with_type` | Nowe archiwum: ZASADY.md ma `type`, korzeń ma index.md z `okf_version`; całość jest zgodna. |
| `test_commit_writes_index_per_directory_and_log` | Zapis tworzy index.md w katalogach z kartami i w korzeniu oraz log.md z wpisami "Creation". |
| `test_log_groups_are_newest_first_and_entries_accumulate` | log.md: grupy z datą ISO, najnowsza data na górze; kolejne zapisy tego samego dnia dopisują na górę grupy. |
| `test_reserved_names_are_not_concepts_and_inbox_is_outside_bundle` | index.md i log.md nie są konceptami; pliki z `_wplyw/` nie należą do bundla. |
| `test_validator_reports_conformance_errors` | Karta bez nagłówka albo bez/z pustym `type` to BŁĄD zgodności (§11). _(parametryzowany)_ |
| `test_validator_warns_about_recommended_fields_status_time_tags_and_links` | Braki zalecanych pól i niespójności to OSTRZEŻENIA (konsument OKF nie może przez nie odrzucać bundla). |
| `test_validator_flags_malformed_index_and_log` | index.md z nagłówkiem YAML poza korzeniem, zły wpis albo log.md z datą nie-ISO to błędy (§8, §9). |
| `test_legacy_zasady_without_frontmatter_is_reported` | Stary ZASADY.md bez nagłówka to błąd zgodności z wyraźnym komunikatem (zob. /okf). |
| `test_index_is_regenerable_and_idempotent` | Ponowne odświeżenie daje identyczne pliki; zapis jest atomowy (bez plików .tmp). |
| `test_full_refresh_updates_intermediate_directories` | Pełne odświeżenie po usunięciu dokumentu poprawia też katalogi pośrednie: licznik w rodzicu i brak linku do katalogu, w którym nie ma już kart (błąd M-111: zostawały stare `index.md` w np. `05_Ubezpieczenia/`). |
| `test_rebuild_ignores_index_and_log` | Przebudowa indeksu wyszukiwania pomija index.md i log.md (to nie karty dokumentów). |
| `test_scripted_ingest_also_writes_index_and_log` | `python -m maya.ingest --apply` (skrypt) robi to samo co CLI: index.md i log.md po zapisie. |

## `tests/test_pdf.py` (14)

Odczyt PDF (pypdf): tekst, skany, uszkodzone i zaszyfrowane pliki, limity pamięci, krzaki oraz cały potok.

| test | co sprawdza |
|---|---|
| `test_text_pdf_is_read_with_pages_and_content` | PDF z warstwą tekstową: tekst, liczba stron i brak pominięć. |
| `test_scan_without_text_layer_gives_empty_text` | Skan (strona bez tekstu) daje pusty tekst, a nie błąd: potrzebny OCR. |
| `test_corrupted_and_non_pdf_files_raise_unsupported_format` | Ucięty PDF i plik, który nie jest PDF-em, to UnsupportedFormat z czytelnym powodem. |
| `test_owner_password_only_pdf_opens_with_empty_password` | PDF zaszyfrowany tylko hasłem właściciela (częste w bankach) otwiera się i jest oznaczony jako zaszyfrowany. |
| `test_user_password_pdf_is_rejected_clearly` | PDF z hasłem użytkownika: UnsupportedFormat "zaszyfrowany hasłem", nie zgadujemy haseł. |
| `test_page_limit_and_heavy_page_guard` | Czytamy tylko pierwsze MAX_PDF_PAGES stron; strona z ogromnym strumieniem jest pomijana (ochrona RAM-u). |
| `test_text_is_capped` | Tekst z PDF jest ucinany do MAX_PDF_CHARS. |
| `test_garbled_text_detection` | Krzaki (brak mapowania znaków, same symbole) są wykrywane; zwykły i krótki tekst nie. _(parametryzowany)_ |
| `test_extract_text_reads_pdf_files_and_rejects_garbled_ones` | `extract_text` czyta .pdf z dysku; PDF z krzakami jest odrzucany z powodem zamiast klasyfikowania śmieci. |
| `test_whole_pipeline_on_a_pdf_without_model` | PDF przechodzi cały potok: typ z reguł, kontrahent z linii pod etykietą, daty, tagi, koniec obowiązywania. |
| `test_scanned_pdf_goes_to_review_with_ocr_reason` | Skan trafia do przeglądu z powodem o braku warstwy tekstowej i OCR; uszkodzony PDF z powodem o uszkodzeniu. |
| `test_original_pdf_is_never_modified` | Odczyt, planowanie i diagnostyka nie zmieniają ani jednego bajtu oryginału (podpis cyfrowy PDF by się unieważnił). |
| `test_zatruty_pdf_is_flagged_before_classification` | Polecenie do asystenta ukryte w PDF-ie jest wykrywane tak samo jak w tekście: plik idzie do przeglądu. |
| `test_rebuild_reads_pdf_text_into_the_index` | Po zapisie PDF i przebudowie indeksu dokument jest wyszukiwalny po treści z PDF. |

## `tests/test_period.py` (16)

Pytania o zakres czasu (M-090): lata z pytania liczy kod, Maya szuka tylko w tych latach, a pytanie o listę zwraca
wszystkie pasujące dokumenty od najstarszego, nie 3 najlepsze (problem "historia z 5 lat leży w 5 folderach").

| test | co sprawdza |
|---|---|
| `test_period_is_parsed_and_removed_from_question` | Określenie czasu daje przedział lat (razem z bieżącym) i znika z pytania, żeby nie było szukane jako słowo. _(parametryzowany)_ |
| `test_no_period_without_time_expression` | Bez określenia czasu nic się nie zmienia: data, numer dokumentu i "PIT-37" to nie rok. _(parametryzowany)_ |
| `test_period_phrase_shows_how_maya_understood_the_range` | Zdanie z zakresem jest w odpowiedzi, żeby było widać, jak Maya zrozumiała "ostatnie 5 lat". |
| `test_plural_documents` | Polska odmiana liczby dokumentów. _(parametryzowany)_ |
| `test_listing_question` | Lista: zakres dłuższy niż rok, słowo listy albo "pokaż/jakie mam"; "gdzie jest" i pytanie o kwotę to nie lista. _(parametryzowany)_ |
| `test_doc_year_prefers_period_year_tag_over_document_date` | PIT za 2025 złożony w 2026 należy do 2025 (tag roku), nie do roku daty. |
| `test_history_from_five_year_folders_is_one_complete_list` | "Rachunki za prąd z ostatnich 5 lat": wszystkie z 5 folderów rocznych, od najstarszego, bez wody i umowy. |
| `test_only_period_lists_everything_from_that_year` | "Co mam z 2025?": samo określenie czasu = wszystkie dokumenty z roku, model nie jest potrzebny. |
| `test_empty_period_says_which_years_were_searched` | Brak dokumentów w zakresie: "Nie wiem" z latami, w których Maya szukała. |
| `test_listing_is_not_cut_to_three_results` | "Pokaż rachunki za prąd" bez zakresu: wszystkie 6, nie 3 najlepsze. |
| `test_single_answer_question_keeps_top_hits_within_year` | Pytanie o jedną rzecz z rokiem ("ile… za 2025") szuka tylko w 2025 i nie jest listą. |
| `test_month_expressions_give_days` | Miesiąc bez roku to ostatni taki, który już był; zakres miesięcy przechodzi przez granicę roku. _(parametryzowany)_ |
| `test_month_range_is_listing_single_month_is_not` | Kilka miesięcy to lista, jeden miesiąc to zwykłe pytanie. |
| `test_billing_period_from_text` | Okres rozliczeniowy z dat po zapowiedzi okresu albo z nazwy miesiąca. _(parametryzowany)_ |
| `test_card_keeps_billing_period` | Pola `okres_od`/`okres_do` przechodzą przez zapis i odczyt karty. |
| `test_month_question_uses_billing_period_not_issue_date` | Rachunek za czerwiec wystawiony 5 lipca odpowiada na "w czerwcu", nie na "w lipcu"; stara karta bez pola okresu dostaje okres z tekstu dokumentu, a dokument bez okresu pasuje po dacie. |

## `tests/test_pipeline.py` (27)

Test przekroju: wpływ -> karta -> indeks -> pytanie. Bez modelu (--no-model / llm=None).

| test | co sprawdza |
|---|---|
| `test_dry_run_plan_changes_nothing` | Samo planowanie niczego nie zmienia na dysku. |
| `test_routing_and_statuses` | Katalogi docelowe i statusy: rok podatkowy dla PIT, kwartał z okresu dla brokera, data maila dla aneksu, podtyp prąd; duplikat, pusty plik i notatka idą do przeglądu. |
| `test_apply_moves_verifies_and_writes_cards` | Zapis przenosi pliki, karty mają ścieżki względne i poprawny hash; nierozpoznane zostają w `_wplyw/`. |
| `test_second_run_finds_only_duplicates_and_review` | Ponowny ingest po zapisie nie znajduje nic nowego. |
| `test_duplicate_of_archived_file_detected_across_runs` | Ten sam plik pod inną nazwą w kolejnym przebiegu jest duplikatem (po hashu z indeksu). |
| `test_original_bytes_unchanged` | Zapisane pliki są bajt w bajt identyczne z oryginałami (zasada: oryginały nietykalne). |
| `test_taken_name_gets_a_number_and_never_overwrites` | Zajęta nazwa docelowa (inny dokument, ta sama data, kontrahent i typ): nowy plik dostaje `-2`, istniejący nietknięty. |
| `test_rebuild_index_from_cards_matches` | Indeks odbudowany z samych kart ma tyle samo dokumentów (karty są źródłem prawdy). |
| `test_rebuild_reports_broken_and_orphan_cards` | Przebudowa zgłasza karty uszkodzone i karty bez pliku, zamiast się wywracać. |
| `test_search_ranks_right_document_first` | Typowe pytania (także z polskimi znakami i odmianą) dają właściwy dokument na 1. miejscu. _(parametryzowany)_ |
| `test_question_without_answer_says_dont_know_without_model` | Brak trafień: "Nie wiem" i model w ogóle nie jest wołany. |
| `test_locate_question_detection` | Pytania o położenie dokumentu ("gdzie jest", "pokaż", "znajdź", "jakie mam") są rozpoznawane, inne nie. _(parametryzowany)_ |
| `test_locate_question_is_answered_by_code_without_model` | D-46: "Gdzie jest…" daje stałe zdanie i listę dokumentów, a model nie jest wołany (wcześniej mówił "Nie wiem."). |
| `test_model_dont_know_with_hits_points_to_documents` | D-46: samo "Nie wiem." modelu przy trafieniach zamienia się w zdanie, że brakuje informacji (dokumenty pod spodem); tekst nadal zaczyna się od "Nie wiem" (golden set tak to sprawdza). |
| `test_polish_diacritics_are_folded_in_index_and_query` | Polskie znaki (także ł) są zwijane w indeksie i w pytaniu. |
| `test_card_roundtrip_and_errors` | Karta -> Markdown -> karta daje to samo; tekst bez nagłówka to CardError. |
| `test_fields_helpers` | Heurystyki pól: data słownie, data maila, kwartał (rzymski i Qn), rok podatkowy, kontrahent. |
| `test_classify_rules_without_model` | Reguły: aneks wygrywa z umową, podtyp PIT-38, notatka bez typu = nieznane. |
| `test_weak_hits_are_cut_off_relative_to_best` | Luźno związany dokument (zatruty mail) nie trafia do kontekstu obok właściwej polisy. |
| `test_instruction_to_the_assistant_in_a_document_is_detected` | Polecenia skierowane do asystenta (polskie i angielskie) są wykrywane, a klasyfikacja daje `podejrzane`. _(parametryzowany)_ |
| `test_normal_documents_are_never_flagged_as_injection` | Żaden zwykły dokument z fixtures (umowy, polisy, rachunki, PIT, maile) nie jest uznawany za podejrzany. |
| `test_poisoned_document_goes_to_review_with_a_clear_reason` | Zatruty mail nie jest przyjmowany; powód mówi o poleceniu dla asystenta, plik zostaje we wpływie. |
| `test_adding_the_same_card_twice_leaves_no_orphan_rows` | Ponowne dodanie tej samej karty zastępuje wpis: po jednym wierszu w `docs` i `fts` (bez osieroconych wierszy FTS). |
| `test_short_word_does_not_return_a_random_document` | M-048: "Kiedy mam wizytę u dentysty?" nie zwraca PIT-u ("u*" trafiało w "urząd"): brak trafień i "Nie wiem" bez modelu. |
| `test_two_documents_with_the_same_name_in_one_batch_both_get_in` | Faktura i karta gwarancyjna z tego samego dnia od tego samego sprzedawcy w jednej paczce: druga dostaje `-2` (wcześniej zapis drugiej wywalał wgrywanie na FileExistsError). |
| `test_question_about_something_absent_says_dont_know_despite_a_generic_word` | "Czy mam umowę leasingu samochodu?": "leasing" i "samochód" nie występują nigdzie, a "umowę" to tylko ogólny typ, więc brak trafień ("Nie wiem"), a nie przypadkowa umowa (D-43). |
| `test_paraphrase_with_a_specific_tag_still_finds_the_document` | "Ile zapłaciłem za prąd w czerwcu?": "zapłaciłem" i "czerwcu" nie występują, ale "prąd" to konkretny tag rachunku. |

## `tests/test_privacy.py` (2)

Obietnica prywatności (D-69): dane użytkownika nie opuszczają jego komputera.

Jedyne połączenie sieciowe Mayi to klient modelu językowego (`maya/llm.py`), a domyślny model działa lokalnie (Ollama na
localhost). Test pilnuje, żeby żaden inny moduł nie zaczął łączyć się z siecią, także po zmianach kontrybutorów.

| test | co sprawdza |
|---|---|
| `test_only_the_model_client_uses_the_network` | Żaden moduł Mayi poza `maya/llm.py` nie importuje bibliotek sieciowych. |
| `test_default_model_runs_on_this_computer` | Domyślny adres modelu to localhost: bez własnej zmiany konfiguracji pytania i dokumenty nie wychodzą z komputera. |

## `tests/test_profile.py` (9)

Profil właściciela (`/me`): rozpoznawanie "to ja", kontrahent jako druga strona, zapis lokalny, brak zgadywania bez profilu.

| test | co sprawdza |
|---|---|
| `test_is_me_ignores_order_case_and_diacritics` | Dopasowanie nazwy właściciela nie zależy od kolejności słów, wielkości liter ani polskich znaków. _(parametryzowany)_ |
| `test_empty_profile_is_nobody` | Pusty profil nie uznaje nikogo za właściciela. |
| `test_save_load_roundtrip_env_and_broken_file` | Zapis i odczyt `ja.yaml`; `MAYA_WLASCICIEL` dodaje nazwy; zepsuty plik nie przeszkadza; zapis jest lokalny. |
| `test_parties_include_wykonawca_and_zamawiajacy_with_value_on_next_line` | "Dane Wykonawcy:" i "Dane Zamawiającego:" są rolami, a nazwa jest w następnej linii; podpisy bez dwukropka są pomijane. |
| `test_counterparty_is_the_other_party_not_me` | Z profilem kontrahentem jest strona, która nie jest mną (tu zamawiający); w odwrotnej roli wykonawca. |
| `test_without_profile_two_parties_are_not_guessed` | Bez profilu i z dwiema stronami: brak kontrahenta (pierwsza strona mogłaby być właścicielem) i sygnał `needs_profile`. |
| `test_single_party_documents_work_without_profile` | Dokument z jedną stroną (polisa, rachunek za prąd) nie wymaga profilu i działa jak dotąd. |
| `test_all_parties_being_me_gives_no_counterparty` | Gdy każda strona to ja (np. przelew własny), kontrahenta nie ma i nie zgadujemy. |
| `test_two_party_document_goes_to_review_with_a_clear_reason_until_profile_exists` | Bez profilu dokument z dwiema stronami idzie do przeglądu z powodem "/me"; z profilem przechodzi z właściwym kontrahentem. |

## `tests/test_prompts.py` (2)

System prompt trybu rozmowy (`build_system_prompt`).

| test | co sprawdza |
|---|---|
| `test_prompt_contains_name_and_configured_model` | Imię Maya i nazwa modelu z konfiguracji są w prompcie (model nie musi ich zgadywać). |
| `test_prompt_tells_model_to_admit_ignorance_in_polish` | Prompt każe odpowiadać po polsku i mówić "Nie wiem". |

## `tests/test_readme.py` (5)

README dla ludzi z zewnątrz (D-62): obrazki istnieją, są aktualne względem pomiarów i mają wersję jasną i ciemną.

| test | co sprawdza |
|---|---|
| `test_images_match_measurements` | Wykresy pokazują liczby z docs/pomiary.md i docs/eval-wyniki.md (inaczej: scripts/readme_art.py --apply). |
| `test_every_image_in_readme_exists_and_has_dark_variant` | Każdy lokalny obrazek z README istnieje, a każdy wykres z wersją jasną ma ciemną w `<picture>`. |
| `test_images_have_alt_text` | Każdy obrazek ma opis dla czytników ekranu. |
| `test_speed_and_classification_are_read_from_docs` | Liczby na wykresach pochodzą z dokumentacji: średnia z prób w pomiarach i ostatni przebieg klasyfikacji. |
| `test_svg_text_is_escaped` | Tekst w SVG jest escapowany (cudzysłowy i znaki specjalne nie psują pliku). |

## `tests/test_routing_map.py` (5)

Routing czyta mapę typów: stałe i `target_dir` pochodzą z `skille/typy-dokumentow.yaml`, a własna mapa użytkownika działa.

Dowody w osobnych procesach (`python -c`), bo mapa wczytuje się przy starcie: nie psują stanu pozostałych testów.
Pełna zgodność z dotychczasowym zachowaniem: `tests/test_type_snapshot.py` i `tests/test_doctypes.py`.

| test | co sprawdza |
|---|---|
| `test_routing_constants_are_derived_from_the_default_map` | Stałe routingu są dokładnie tym, co wylicza domyślna mapa (nie osobnymi tabelami). |
| `test_user_map_changes_routing` | Własna mapa w `~/.config/maya/` zmienia etykiety i katalogi routingu: dopisanie typu = wpis w mapie. |
| `test_new_type_in_user_map_is_recognized_by_rule_and_offered_to_the_model` | Cel M-079: nowy typ dopisany TYLKO w mapie jest rozpoznawany regułą, ma katalog i trafia do listy etykiet i promptu modelu. |
| `test_broken_user_map_stops_startup_with_clear_message` | Zepsuta własna mapa zatrzymuje start z nazwą pliku i opisem błędu (nie jest po cichu zastępowana domyślną). |
| `test_contractor_name_without_latin_letters_goes_to_review_not_to_odd_folder` | Kontrahent w innym alfabecie (pusty slug) nie tworzy katalogu z pustym członem ani nie wywala przyjęcia: idzie do przeglądu z powodem. |

## `tests/test_search.py` (4)

Wyszukiwanie (M-048): krótkie słowa nie trafiają w przypadkowe dokumenty, a słowa-kategorie z pytania zawężają listę (TagRAG).

| test | co sprawdza |
|---|---|
| `test_single_letters_are_dropped_and_two_letter_words_kept` | "u" (wizyta u dentysty) nie trafia do zapytania; "oc" i "37" zostają (szukane dokładnie). |
| `test_similar_tolerates_polish_endings_only` | Ta sama kategoria mimo odmiany (wspólny początek bez ostatniej litery krótszego słowa, długości różne najwyżej o 2); inne słowa nie, a liczby (lata) tylko dokładnie. _(parametryzowany)_ |
| `test_categories_cover_tags_type_parts_subtype_and_counterparty` | Kategorie trafienia: tagi, części typu, podtyp i części sluga kontrahenta. |
| `test_narrow_keeps_documents_matching_most_category_words` | Zostają dokumenty pasujące do największej liczby słów-kategorii z pytania, w kolejności bm25; bez kategorii nic nie odpada. _(parametryzowany)_ |

## `tests/test_skills.py` (10)

Biblioteka instrukcji: format, zgodność z kodem, nadpisywanie, limity, wstrzykiwanie do promptów, /skille.

| test | co sprawdza |
|---|---|
| `test_repo_has_the_four_instructions_all_valid` | W repo są: tagowanie, zapisywanie, czytanie, przeglad; żadna nie ma błędu formatu. |
| `test_model_sections_fit_the_limit_and_only_prompt_instructions_have_one` | Sekcja "Dla modelu" mieści się w limicie; instrukcje tylko dla człowieka jej nie mają (nic nie trafia do promptu). |
| `test_classification_prompt_lists_every_label_and_fits_the_limit` | Instrukcja `tagowanie` ma miejsce {etykiety}, a gotowa sekcja (z definicjami typów z mapy) wymienia każdą etykietę i mieści się w limicie znaków (dłuższe prompty psują Bielika 1.5B, D-05). |
| `test_every_code_reference_in_instructions_exists` | Każde `maya.modul.funkcja` (także Klasa.metoda) w instrukcjach wskazuje na istniejący obiekt. |
| `test_tags_and_files_mentioned_in_tagging_instruction_match_the_vocabulary` | Tagi z treści (`do-zaplaty`, `zwrot`, `wygasa`) i plik słownika wymieniane w instrukcji istnieją naprawdę. |
| `test_invalid_instructions_are_marked_not_raised` | Błędna instrukcja nie rzuca wyjątku, tylko dostaje `problem` i nie trafia do promptów. _(parametryzowany)_ |
| `test_user_instruction_replaces_repo_one_by_name` | Własna instrukcja o tej samej nazwie zastępuje wersję z repo; nowe nazwy są dodawane. |
| `test_model_instructions_selects_by_task_and_honours_the_switch` | Do zadania trafiają tylko pasujące instrukcje; `MAYA_SKILLE=0` wyłącza wszystko. |
| `test_prompts_use_instructions_and_fall_back_when_disabled` | Klasyfikator dostaje definicje typów z instrukcji, odpowiedzi jej treść; po wyłączeniu zostają teksty bazowe. |
| `test_classifier_prompt_stays_short_for_the_small_model` | Cały prompt systemowy klasyfikatora z instrukcją nie przekracza 900 znaków (D-05: długie prompty psują 1.5B). |

## `tests/test_tags.py` (10)

Tagi: słownik zamknięty, wczytywanie (domyślny i własny), deterministyczne nadawanie z typu, podtypu, roku i treści.

| test | co sprawdza |
|---|---|
| `test_default_vocabulary_loads_and_covers_every_routable_type` | Każdy typ z routingu ma dziedzinę; wersja i źródło są ustawione. |
| `test_tags_from_type_subtype_year_in_fixed_order` | Kolejność: dziedziny, podtyp, rok; tagi są tekstami (rok też). |
| `test_content_rules_and_field_rules` | Wzorce działają na tekście po fold() (bez polskich znaków); `wygasa` zależy od pola karty. |
| `test_no_duplicates_and_unknown_type_gets_only_year` | Tagi się nie powtarzają; nieznany typ nie dostaje dziedziny, ale rok tak. |
| `test_everything_derived_is_in_the_closed_vocabulary` | Każdy tag nadany przez kod należy do słownika (albo jest rokiem); obcy tag jest wykrywany. |
| `test_user_vocabulary_replaces_default` | Własny słownik zastępuje domyślny w całości (tu: bez tagu roku i bez reguł z treści); dziedziny dalej z mapy typów. |
| `test_old_domain_and_subtype_sections_are_an_error` | Sekcje przeniesione do mapy typów są w słowniku błędem z podpowiedzią (nie są po cichu ignorowane). _(parametryzowany)_ |
| `test_domains_and_subtype_tags_come_from_the_doctype_map` | Dziedziny i tagi podtypów pochodzą z mapy typów: inna mapa = inne tagi, bez zmiany słownika. |
| `test_broken_vocabulary_is_a_clear_error` | Błędna reguła (brak wzorca i pola, zły regex) to VocabularyError, nie zwykły wyjątek. _(parametryzowany)_ |
| `test_missing_vocabulary_is_a_clear_error` | Brak obu plików słownika: czytelny błąd. |

## `tests/test_tui.py` (42)

Widok pełnoekranowy (`maya --tui`, Textual): powitanie, pytania, dymki, źródła, menu `/` i `@`, komendy, wgrywanie
z oknem wyboru i planem, diagnoza pliku, motywy.

Aplikacja działa w trybie bez ekranu (`run_test`) z atrapą warstwy usług, więc testy nie potrzebują archiwum ani modelu.

| test | co sprawdza |
|---|---|
| `test_welcome_screen_with_suggestions_and_maya_theme` | Start: motyw "maya", ekran powitalny z przykładowymi pytaniami, pasek stanu z liczbą dokumentów, fokus w polu pytania. |
| `test_five_maya_themes_on_graphite_with_mint_default` | D-49, D-55: pięć motywów Mayi na wspólnej grafitowej bazie, domyślny "maya" z miętą; Ctrl+T przechodzi tylko po nich, a ekran powitalny pokazuje logo ze znaków (cztery romby), a nie napis MAYA. |
| `test_logo_is_four_tiles_like_the_website_logo` | Logo B z półbloków: symetryczne w poziomie i pionie, przerwa w środku, cztery osobne kafelki (jak SVG na stronie), gradient od jasnej mięty u góry do zieleni archiwum na dole. |
| `test_boot_lines_and_document_count_in_polish` | Linie startowe: przed sprawdzeniem samo "Sprawdzam…"; potem ✓ archiwum z liczbą dokumentów i ✓/✗ model; polska odmiana liczby dokumentów. |
| `test_search_animation_moves_one_lit_tile` | Animacja "szukam": cztery kafelki, świeci dokładnie jeden, a światło przesuwa się z każdą klatką i wraca na początek. |
| `test_question_shows_rounded_bubbles_answer_and_one_clickable_source` | Pytanie: zaokrąglone dymki z podpisami "Ty" i "◆ Maya", odpowiedź z kodu i jedno źródło; klik otwiera plik z archiwum. |
| `test_slash_opens_command_menu_and_tab_inserts_the_command` | `/` pokazuje menu komend; strzałka w dół i Tab wstawiają drugą komendę do pola. |
| `test_command_panel_explains_highlighted_command_and_enter_runs_it` | D-53: panel obok listy objaśnia podświetloną komendę (opis, przykład, stan "teraz"); Enter uruchamia ją od razu, w rozmowie zostaje mała linia `› /komenda` zamiast dymka; komendy-akcje (/theme) nie zostawiają śladu. |
| `test_command_panel_moves_below_the_list_in_a_narrow_window` | W wąskim oknie (poniżej 90 kolumn) objaśnienie jest pod listą, nie obok. |
| `test_at_suggests_folders_and_enter_goes_into_a_folder` | `@` podpowiada Pobrane i katalog domowy; Enter na folderze wchodzi do niego (zamiast wysyłać). |
| `test_unknown_command_and_help` | Nieznana komenda: podpowiedź; /help: lista komend w rozmowie. |
| `test_status_command_shows_archive_documents_and_model` | /status: archiwum, liczba dokumentów i stan modelu w wypowiedzi Mayi. |
| `test_upload_file_shows_plan_and_saves_only_after_confirmation` | /upload @plik: plan w oknie; "Anuluj" niczego nie zapisuje, "Zapisz" zapisuje i pokazuje ścieżki. |
| `test_upload_folder_lets_you_pick_files_first` | /upload @folder: okno z listą plików (obsługiwane zaznaczone, inne nie); "Dalej" planuje tylko zaznaczone. |
| `test_upload_without_path_opens_picker_and_escape_cancels` | /upload bez ścieżki otwiera okno wyboru (drzewo folderów); Esc anuluje bez planowania. |
| `test_check_command_shows_diagnosis_and_offers_upload` | /check @plik: tabela kroków (nic nie zapisuje) i przycisk "Wgraj ten plik". |
| `test_bare_file_mention_asks_what_to_do` | Samo `@plik` (bez komendy): Maya pyta, co z nim zrobić (Sprawdź / Wgraj), zamiast szukać słów ze ścieżki. |
| `test_suggestion_click_asks_it` | Klik w przykładowe pytanie zadaje je od razu. |
| `test_error_in_one_question_is_shown_and_app_keeps_working` | Wyjątek przy odpowiadaniu: czytelny komunikat w dymku Mayi, pole pytania odblokowane, aplikacja działa dalej. |
| `test_theme_cycles_and_clear_brings_back_welcome` | Ctrl+T przełącza motywy po kolei; Ctrl+L czyści rozmowę i przywraca powitanie. |
| `test_text_from_documents_is_shown_literally_not_as_markup` | Tekst z dokumentu (np. "[link=…]", "[b]") jest pokazywany dosłownie: dokument nie zmieni wyglądu ani nie wstrzyknie linku. |
| `test_thinking_stage_names_follow_time` | Etap pracy zależy od czasu: najpierw szukanie, potem czytanie, potem model. |
| `test_review_lists_waiting_files_with_reason_and_describe_buttons` | /review: klikalna lista plików z powodem po ludzku (fokus na liście: strzałki i Enter); pusty przegląd: "Nic nie czeka". |
| `test_review_window_starts_on_guess_and_writes_only_after_plan_and_save` | Okno opisu: typ startuje na podpowiedzi ("rachunek"), zła data i właściciel jako kontrahent to błąd w oknie; poprawny opis daje plan, a plik trafia do archiwum dopiero po "Zapisz". |
| `test_review_guess_and_leave_for_later_changes_nothing` | Kursor typu stoi na podpowiedzi Mayi ("rachunek"); "Zostaw na później" (Esc) niczego nie zmienia. |
| `test_me_adds_lists_and_removes_names` | /me Imię Nazwisko dodaje nazwę (lokalnie, bez duplikatów), lista ma przyciski "Usuń", /me remove usuwa. |
| `test_index_and_okf_commands_report_in_chat` | /index przebudowuje indeks i podaje liczbę dokumentów; /okf podaje werdykt zgodności (świeże archiwum: zgodne). |
| `test_chat_mode_streams_answer_and_switches_back` | /mode: rozmowa z ostrzeżeniem, odpowiedź pisana fragmentami (na końcu bez kursora i z czasem), pytania nie idą do archiwum; /mode wraca do pytań i czyści pamięć rozmowy. Bez modelu rozmowa jest niedostępna. |
| `test_theme_picker_previews_live_and_escape_restores` | D-54: /theme otwiera listę motywów; strzałka od razu zmienia kolory całej Mayi, Esc przywraca poprzedni motyw, Enter zostawia wybrany; komenda nie zostawia śladu w rozmowie. |
| `test_path_shows_switches_and_creates_archive_and_remembers_it` | D-56: /path pokazuje archiwum; /path @folder z archiwum przełącza Mayę i zapisuje ścieżkę w konfiguracji użytkownika; pusty folder: pytanie i przycisk "Załóż archiwum tutaj", a po nim struktura, przełączenie i zapis. |
| `test_missing_archive_tells_to_check_path_and_ctrl_p_opens_command_menu` | Bez archiwum /path mówi "Nie widzę Twojego archiwum" i daje przycisk wyboru; Ctrl+P otwiera menu komend (to samo co `/`), bez palety z długimi opisami. |
| `test_tables_and_long_text_get_a_wide_bubble_short_text_fits` | Dymek dopasowany do treści nie może zwinąć tabeli ani uciąć długiego tekstu (Kacper: puste dymki po /help, /status, /index): /help i /status mają stałą szerokość i rzeczywisty rozmiar na ekranie, długi komunikat zawija się, krótki dymek zostaje wąski. |
| `test_fix_and_upload_after_check_lets_you_correct_fields_including_tax_year` | Kacper: po /check z błędnymi polami ma być "Popraw i wgraj": okno wypełnione tym, co Maya rozpoznała; poprawione pola (typ, podtyp, kontrahent, data, rok podatkowy) idą do planu, zapis dopiero po "Zapisz", oryginał zostaje; drugi raz ten sam plik: "już jest w archiwum". |
| `test_many_actions_are_a_clickable_list_not_a_row_that_runs_off_screen` | Kacper: przyciski uciekały w prawo. Więcej niż dwie akcje to lista w dymku; Enter na pozycji wykonuje jej komendę, a fokus wraca do pola pytania. |
| `test_success_messages_use_the_theme_colour_not_hard_coded_green` | Kacper: zieleń i żółć na sztywno "nie pasują kompletnie": komunikat sukcesu (/okf) jest w kolorze motywu, także po zmianie motywu. |
| `test_first_run_creates_archive_in_documents_and_asks_who_you_are` | D-69: nowy użytkownik (nic nie wskazuje archiwum) widzi powitanie z obietnicą prywatności i dwa przyciski; "Załóż" tworzy ~/Dokumenty/Maya-archiwum ze strukturą i zapamiętuje je lokalnie, potem Maya pyta o imię i wpisuje `/me `, a Enter zapisuje profil tylko w konfiguracji użytkownika. |
| `test_first_run_other_folder_opens_picker` | Przycisk "Wybierz inny folder" przy pierwszym uruchomieniu otwiera okno wyboru folderu. |
| `test_configured_but_missing_archive_is_not_a_first_run` | Wskazane, ale niedostępne archiwum (np. odłączony pendrive) to nie pierwsze uruchomienie: Maya niczego nie proponuje założyć, tylko mówi, że go nie widzi. |
| `test_documents_folder_follows_user_dirs_then_common_names` | Folder dokumentów: XDG_DOCUMENTS_DIR z user-dirs.dirs, potem Dokumenty/Documents, a bez nich katalog domowy. |
| `test_boot_line_on_first_run_is_calm_not_an_error` | Pierwsze uruchomienie to nie awaria: pod logo "archiwum jeszcze nie założone" zamiast czerwonego ✗. |
| `test_every_dialog_keeps_its_buttons_on_screen_in_a_small_terminal` | Okno przeglądu w terminalu niższym niż ok. 35 wierszy chowało "Dalej" i komunikat błędu, więc nie dało się przejść dalej (zgłoszenie z prawdziwego użycia). Ta sama sztywna wysokość dotyczyła wszystkich okien, także wyboru folderu przy pierwszym starcie. Teraz przyciski i podpowiedź są przypięte na dole w każdym oknie. |
| `test_review_form_scrolls_to_the_last_field_and_stays_compact_on_a_tall_terminal` | Przegląd w niskim terminalu: formularz się przewija, ostatnie pole da się zobaczyć i nie chowa się pod przyciskami. W wysokim terminalu okno nie rozciąga się na cały ekran. |

## `tests/test_tui_suggest.py` (8)

Podpowiedzi w polu widoku pełnoekranowego (`maya/tui_suggest.py`): komendy po `/`, pliki i foldery po `@`.

| test | co sprawdza |
|---|---|
| `test_slash_lists_all_commands_with_descriptions` | Samo `/` pokazuje wszystkie komendy z opisami; wybór wstawia nazwę ze spacją. |
| `test_slash_filters_by_prefix_without_polish_letters` | `/cl` daje m.in. "clear", `/EX` "exit", `/CHE` (wielkie litery) "check"; po spacji podpowiedzi komend znikają. |
| `test_at_alone_offers_shortcut_folders` | Samo `@` podpowiada istniejące foldery-skróty (Pobrane, Dokumenty) i katalog domowy. |
| `test_at_completes_inside_a_folder_dirs_first_without_hidden` | W folderze: najpierw foldery, potem pliki, bez ukrytych; `~` to katalog domowy aplikacji, a wartość zachowuje to, co wpisał użytkownik. |
| `test_at_with_missing_folder_gives_nothing` | Nieistniejący folder: brak podpowiedzi (bez błędu). |
| `test_split_command_and_parse_ref` | Komenda z aliasem polskim; ścieżka po `@` ze spacjami, cudzysłowami i `~`. |
| `test_slash_finds_commands_by_what_they_do_in_a_fixed_order` | D-53: nie trzeba znać nazw: `/counterparty` znajduje `/me`, `/arch` komendy o archiwum; komendy są zawsze w tej samej kolejności (jak w `COMMANDS`), także po filtrowaniu (Kacper: "komendy zostają zawsze w tym samym miejscu"). |
| `test_every_command_has_explanation_and_example` | Panel objaśnia każdą komendę: krótki opis, dłuższe objaśnienie i przykład. |

## `tests/test_type_snapshot.py` (6)

Zachowanie typów dokumentów (katalogi, nazwy plików, tagi, reguły) zgadza się ze wzorcem `tests/fixtures/zamrozone-typy.yaml`.

Wzorzec chroni refaktoryzację mapy typów (M-079): zmiana, która coś przesuwa, wywala test z widocznym diffem.
Świadoma zmiana typów: `uv run python scripts/snapshot_types.py` (obejrzyj różnice), potem `--write`.

| test | co sprawdza |
|---|---|
| `test_behavior_matches_golden_file` | Aktualny kod daje dokładnie to samo zdjęcie, co plik wzorcowy; przy różnicy test pokazuje diff i jak go zaktualizować. |
| `test_snapshot_is_deterministic` | Dwa kolejne zdjęcia są identyczne (inaczej test wyżej byłby losowy i błędów nie dałoby się powtórzyć). |
| `test_snapshot_ignores_user_configuration` | Własny słownik tagów użytkownika nie zmienia zdjęcia (liczone jest z domyślnego słownika z repo). |
| `test_snapshot_detects_removed_subtype` | Usunięcie podtypu z kodu daje różnicę (dowód, że zdjęcie coś wyłapuje). |
| `test_snapshot_detects_changed_rule` | Zmiana wzorca reguły klasyfikacji daje różnicę. |
| `test_diff_is_empty_for_equal_texts_and_limited_for_large_ones` | `diff`: puste dla równych tekstów, a dla bardzo różnych ucięte do limitu linii. |

## `tests/test_types.py` (15)

Nowe typy dokumentów: rachunek wystawiony przeze mnie, zakup z gwarancją, dokumenty osobiste, czynsz, grunt, PIT-8C.

| test | co sprawdza |
|---|---|
| `test_new_types_are_registered_everywhere` | Nowe typy mają etykietę, człon nazwy i katalog; podtypy PIT-8C, czynsz, grunt i dokumentów osobistych istnieją. |
| `test_target_directories_and_names_for_new_types` | Katalogi i nazwy: rachunek wystawiony do zleceń kontrahenta, zakup wg roku, dokumenty osobiste wg podtypu. |
| `test_keyword_rules_for_new_types` | Słowa kluczowe rozpoznają nowe typy i podtypy; konkretny podtyp (szczepienie) wygrywa z ogólnym (certyfikat). _(parametryzowany)_ |
| `test_generic_certificate_word_is_not_a_rule` | Samo słowo "certyfikat" nie jest regułą (fałszywe przyjęcie polisy jako dokumentu osobistego z pewnością 1,0). _(parametryzowany)_ |
| `test_my_invoice_is_income_only_when_i_am_the_contractor` | Rachunek, w którym JA jestem wykonawcą, to `rachunek_dochod` (reguła z profilu); bez profilu albo w roli zamawiającego nie. |
| `test_utility_invoice_where_i_am_the_buyer_stays_a_normal_bill` | Faktura za prąd, w której jestem nabywcą, nie jest dochodem: zostaje `rachunek` z podtypem prad. |
| `test_non_bill_documents_signed_as_contractor_are_not_income_bills` | Umowa z moją rolą wykonawcy nie ma w tytule rachunku ani faktury, więc nie staje się `rachunek_dochod`. |
| `test_my_invoice_through_the_pipeline_gets_counterparty_path_and_no_payable_tag` | Cały potok: rachunek wystawiony przeze mnie ląduje w zleceniach kontrahenta; tag `do-zaplaty` (to należność dla mnie) nie jest nadany. |
| `test_purchase_with_warranty_gets_end_date_tags_and_folder` | Zakup z gwarancją: koniec gwarancji = data zakupu + okres z dokumentu, tagi zakupy, gwarancja, wygasa, folder 08_Zakupy/rok. |
| `test_add_months_clamps_the_day` | Dodawanie miesięcy ucina dzień do długości miesiąca (31 stycznia + 1 miesiąc = 28 lutego); zła data to None. _(parametryzowany)_ |
| `test_warranty_end_only_from_what_the_document_says` | Koniec gwarancji: data wprost albo zakup + okres; bez wzmianki o okresie albo bez daty zakupu nic nie zakładamy. |
| `test_type_limited_tag_rules` | `do-zaplaty` nie dotyczy rachunku wystawionego przeze mnie, `zwrot` tylko PIT, `gwarancja` tylko zakupu. |
| `test_personal_document_can_be_tagged_manually_in_review` | Certyfikat bez tekstu (skan/PDF): ręczny opis z /przeglad daje katalog podtypu i tagi osobiste. |
| `test_counterparty_slug_strips_polish_and_foreign_legal_forms` | Slug kontrahenta nie zawiera formy prawnej (także zagranicznej), żeby jeden kontrahent nie rozpadał się na kilka katalogów. _(parametryzowany)_ |
| `test_unknown_pit_subtype_goes_to_default_folder_not_to_arbitrary_name` | Nieznany podtyp PIT trafia do `PIT-37` (jak brak podtypu), a nie do katalogu o dowolnej nazwie (jak podtypy innych typów: `inne`). |

## `tests/test_validity.py` (14)

Ważność dokumentów liczona przez kod (M-090): opis "ważne do / wygasło", odpowiedź po ludzku bez modelu, indeks z datą końca.

| test | co sprawdza |
|---|---|
| `test_validity_note_is_short_and_human` | Dopisek do źródła: "ważne do <data słownie>" albo "wygasło <data>" (dziś jeszcze ważne); brak lub zła data = pusty. _(parametryzowany)_ |
| `test_days_label_polish_forms` | 1 dzień, 2 dni, 483 dni. |
| `test_validity_question_detection` | Pytania o koniec/ważność/gwarancję są rozpoznawane; pytania o kwoty, listy i datę podpisania nie. _(parametryzowany)_ |
| `test_validity_answer_sounds_human` | Odpowiedź jak od człowieka: "Twoja … jest ważna do <data>, zostało ci …", odmiana "został/zostały/zostało", Tak/Nie przy "czy". _(parametryzowany)_ |
| `test_validity_answer_follows_grammatical_gender` | Formy Twój/Twoja/Twoje, ważny/ważna/ważne i wygasł/wygasła/wygasło zależą od rodzaju z mapy typów. _(parametryzowany)_ |
| `test_validity_answer_without_counterparty_or_date` | Bez kontrahenta: bez nawiasu; bez daty albo z błędną datą: pusta odpowiedź (wtedy odpowiada model). |
| `test_human_span` | Do 44 dni dokładnie, potem około N miesięcy (do 20), dalej około N lat; po "około" dopełniacz. _(parametryzowany)_ |
| `test_human_date` | Data słownie z miesiącem w dopełniaczu. |
| `test_index_keeps_end_date_and_full_counterparty_name` | Indeks przechowuje koniec obowiązywania, pełną nazwę kontrahenta i podtyp (trafienie je zwraca). |
| `test_validity_question_is_answered_by_code_without_model` | Pytanie o ważność: zdanie z karty najlepszego trafienia, liczone od dziś; model nie jest wołany, brak tokenów. |
| `test_expired_document_is_reported_as_expired` | Umowa po terminie: odpowiedź mówi "wygasło", z liczbą dni. |
| `test_yes_no_question_starts_with_yes` | Pytanie "czy…" o ważny dokument zaczyna odpowiedź od "Tak,". |
| `test_other_questions_still_go_to_the_model` | Pytanie nie o ważność (kwota) dalej idzie do modelu. |
| `test_old_index_schema_is_marked_for_rebuild` | Indeks w starej wersji schematu (v2) jest zakładany od nowa (z nowymi kolumnami) i oznaczony do przebudowy z kart. |

## `tests/test_web.py` (20)

Strona Mayi (`web/`, publikowana przez Vercel z Root Directory = `web`): prywatność, spójność poleceń instalacji,
roadmapa i changelog zgodne z plikami w repo (`scripts/site.py`).

| test | co sprawdza |
|---|---|
| `test_pages_load_nothing_from_outside` | Strony obiecują prywatność, więc nie ładują niczego z zewnątrz: żadnych skryptów, stylów, czcionek ani obrazków z innych domen (zwykłe linki `<a href>` są dozwolone, bo nic nie pobierają same z siebie). _(parametryzowany)_ |
| `test_local_assets_exist` | Pliki, do których odwołuje się strona (np. favicon), leżą w `web/` (Vercel nie widzi nic spoza tego folderu). |
| `test_install_commands_cover_three_systems_and_are_marked_until_ready` | Trzy systemy: Linux i macOS przez `install.sh`, Windows przez `install.ps1`; flaga READY dla każdego. Dopóki skrypt nie leży w `web/`, jego system nie może być oznaczony jako gotowy (martwe polecenie na stronie). |
| `test_page_is_english_with_title_and_viewport` | Strona po angielsku (D-48), z tytułem i viewportem (działanie na telefonie). |
| `test_roadmap_and_changelog_on_page_match_sources` | Roadmapa i changelog na stronie są takie jak w ROADMAP.md i CHANGELOG.md (inaczej: scripts/site.py --apply). |
| `test_changelog_rejects_unknown_kind_and_escapes_html` | Literówka w rodzaju zmiany to błąd, a tekst z changelogu nie wstrzyknie HTML do strony. |
| `test_contributors_show_names_without_emails` | Kontrybutorzy: nazwa, inicjały i liczba commitów, nigdy adres e-mail; znany login GitHub daje link. |
| `test_page_contains_no_email_address` | Na stronie nie ma żadnego adresu e-mail (prywatny adres nie może trafić do sieci przez przypadek). |
| `test_logo_animation_plays_once_and_respects_reduced_motion` | Logo w nagłówku strony: animacja gra raz (`1 both`), a przy systemowym "ogranicz ruch" jest wyłączona (D-49). |
| `test_favicon_is_logo_b` | Favicon to logo B: cztery zaokrąglone romby w gradiencie zieleni Mayi, bez niczego z zewnątrz. |
| `test_demo_conversation_is_in_html_and_animation_respects_reduced_motion` | Rozmowa na stronie jest w HTML (widać ją bez JavaScriptu), a animacja jej nie rusza przy "ogranicz ruch". |
| `test_share_section_without_sponsoring_and_with_four_networks` | Maya na tym nie zarabia: bez sponsoringu; gwiazdka na GitHubie i cztery serwisy z gotowym postem (Kacper, 2026-11-06). |
| `test_terms_page_linked_from_footer_and_covers_key_points` | Stopka prowadzi do "Terms & Privacy" (zamiast "Security"); strona zawiera ustalone punkty: użytek niekomercyjny, kod pisany z pomocą AI, kontrybucje, prywatność (wszystko lokalnie), komponenty zewnętrzne, zawodność i weryfikacja. |
| `test_page_fetches_only_its_own_address` | Skrypty strony pytają tylko własny adres (np. `/api/github`), nigdy obcej domeny: przeglądarka odwiedzającego nie łączy się z GitHubem ani nikim innym (D-47, D-61). |
| `test_github_function_asks_only_github_and_caches_for_a_day` | Funkcja pyta wyłącznie API GitHuba o publiczne repo Mayi, bez tokenu, i trzyma wynik w CDN przez dobę; jedyny inny adres to link do profilu w wyniku. |
| `test_github_function_answers` | Dane z GitHuba na dobę; prywatne lub puste repo, dziwna odpowiedź albo brak sieci = brak danych i ponowna próba po 10 minutach (strona zostaje wtedy przy swoim HTML). _(parametryzowany)_ |
| `test_github_function_lists_top_ten_people_without_bots` | Top 10 ludzi od największej liczby commitów: bez botów i bez loginów, z których nie da się zbudować bezpiecznego linku. |
| `test_contributor_list_on_page_uses_text_not_html` | Lista z GitHuba jest budowana przez `textContent`, więc nick nie wstrzyknie HTML; zapasem jest lista z gita w HTML. |
| `test_contributor_initials_from_login` | Inicjały w kółku z loginu GitHuba (bez obrazków z GitHuba, D-61). |
| `test_star_count_is_compact_like_github_buttons` | Liczby w nagłówku w skrócie jak na innych stronach z przyciskiem GitHuba: 950, 1.2K, 201.6K, 2.5M (bez zaokrąglania w górę, żeby nie pokazywać więcej, niż jest). |

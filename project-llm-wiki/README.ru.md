# LLM Wiki проекта

[English](README.md)

Скажите агенту **«Создай LLM Wiki в этом проекте»**. Навык превращает код и документы репозитория в структурированную Markdown-базу знаний. В ней есть оглавление, тематические страницы и ссылки на первоисточники. Спросите, например, «где описано правило выпуска и почему оно устроено именно так?».

В подходящем репозитории автообновление настраивается сразу. Когда PR сливается в `main`, GitHub ставит задачу в очередь, а исполнитель на вашем компьютере запускает OpenWiki. Она обновляет затронутые страницы, проходит проверки и открывает PR с результатом. Когда правила репозитория разрешают автослияние, штатный шаг `openwiki-mac-publish` сливает проверенный PR Wiki. Чтобы переключить существующий workflow с ручного слияния, замените в нём прежний издатель. `OPENWIKI_USE_LOCAL_GH=true` выбирает локальный вход GitHub CLI. Подтвердите, что PR слит и в `main` появились страницы и снимок источников. Повтор на тех же исходниках пропускается, а пропущенный запуск догоняется из очереди или расписания.

## Установка

Выберите систему. Нужны Git, Python 3.10 или новее и установленный агент. Для фонового обновления нужны GitHub CLI с действующим входом и доверенный личный приватный репозиторий с веткой `main`.

Сначала скачайте комплект и перейдите в каталог установщика:

```sh
git clone https://github.com/kama34/kama-skills.git
cd kama-skills/project-llm-wiki/.claude/skills/project-llm-wiki/scripts
```

| Система | Команда | Дополнительные требования |
|---|---|---|
| macOS, Apple Silicon | `./install-mac codex` | Установщик сам добавит закреплённую версию Node.js |
| Windows, PowerShell | `python install.py codex` | Node.js 22.22 или новее, npm и Git for Windows |
| Linux | `python3 install.py codex` | Node.js 22.22 или новее и npm |

Вместо `codex` можно указать `claude`, `cursor` или `grok`. Установщик подключит локальный OpenWiki к уже установленному агенту. В macOS и Linux добавьте `~/.local/bin` в PATH агента. В Windows добавьте `%USERPROFILE%\.local\bin` в PATH пользователя и переоткройте терминал, если хотите запускать команды из этого каталога по имени. Перезапустите агент, откройте нужную папку и попросите создать Wiki. Если в папке нет Git, навык предложит подключение или инициализацию и дождётся вашего решения. При локальном Git без `origin` можно создать Wiki сразу, а GitHub подключить позже. Фраза «Создай LLM Wiki только локально» явно выбирает локальный режим.

## Автообновление на Windows и Linux

1. В настройках приватного репозитория GitHub откройте **Actions → Runners → New self-hosted runner**. Следуйте командам GitHub для своей системы и при регистрации добавьте метку `openwiki-local`. Для этого можно дописать `--labels openwiki-local` к команде конфигурации. [Регистрация исполнителя GitHub Actions](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/add-runners)
2. Запустите runner через `run.cmd` на Windows или `./run.sh` на Linux под тем же пользователем ОС, который установил навык и вошёл в ChatGPT и GitHub CLI. Если запускаете как службу, выберите этого пользователя и проверьте, что службе доступны Git, Bash, Node.js, Python и GitHub CLI. [Запуск в качестве службы](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/configure-the-application)
3. Из папки проекта свяжите его с установленным runner. Подставьте путь к каталогу, где GitHub создал файл `.runner`.

Windows (PowerShell):

```powershell
python "$HOME/.local/bin/openwiki-local-register.py" --runner-dir "C:/actions-runner"
```

Linux:

```sh
python3 "$HOME/.local/bin/openwiki-local-register.py" --runner-dir "$HOME/actions-runner"
```

4. Попросите агента подключить автообновление Wiki. Он поставит шаблон `openwiki-portable-update.yml` в проект и проверит права на создание PR. Рабочий процесс начнёт действовать после попадания в `main`. Если уже используется шаблон для Mac, замените его в том же файле workflow при переезде на новый runner.

## Как используется вход

| Где работает модель | Как войти |
|---|---|
| В чате Codex | `openwiki-host-setup codex --login` |
| В Claude Code по подписке | `openwiki-host-setup claude --login` |
| В Cursor | `openwiki-host-setup cursor --login` |
| В Grok Build | `openwiki-host-setup grok --login` |
| В фоновом процессе по подписке ChatGPT | На Mac запустите `openwiki-mac-login`. На Windows и Linux запустите `node "$HOME/.local/share/openwiki-mac/toolkit/openwiki-login.mjs"`. Подтвердите вход в OpenAI один раз для пользователя ОС. |

На Windows и Linux для входа в выбранный агент укажите его имя и `--login` при запуске `install.py` или воспользуйтесь командой входа самого агента. Если в агенте уже есть действующий вход, выполните установку без `--login`. В Claude Code или Cursor проверьте наличие OpenWiki в списке MCP. В Grok Build установщик регистрирует тот же локальный MCP-сервер. Сессии этих агентов действуют в их приложениях. Фоновая служба использует собственную настройку модели.

### Другие фоновые модели

По явному выбору владельца фоновый запуск может работать через платный Anthropic API или xAI API. Для Anthropic сохраните ключ как `ANTHROPIC_API_KEY` в закрытом файле `~/.openwiki/.env` с помощью мастера OpenWiki или локального редактора. Для xAI запишите только ключ в отдельный файл `~/.openwiki/xai-api-key` и установите права командой `chmod 600 ~/.openwiki/xai-api-key`. Служба использует официальный адрес xAI. В Windows ограничьте доступ к файлу с ключом своей учётной записью, SYSTEM и локальными администраторами через свойства безопасности файла. Далее выберите провайдера и модель при регистрации. На Mac из нужного проекта запустите `openwiki-mac-enroll --provider anthropic --model <id>` или `openwiki-mac-enroll --provider xai --model <id>`, подставив доступную в вашем аккаунте модель. На Windows и Linux добавьте те же параметры `--provider` и `--model` к команде регистрации runner выше. Для возврата к подписке ChatGPT повторите выбранную для вашей ОС команду регистрации с параметром `--provider chatgpt`.

## Где хранятся данные

Источники ограничиваются правилами проекта и `.openwikiignore`. При фоновом запуске OpenWiki передаёт модели разрешённые материалы. GitHub получает готовые Markdown-страницы и ссылки. Локальная конфигурация авторизации хранится за пределами Git. Установщик отключает статистику OpenWiki. Фоновый runner подключайте только к репозиториям, где вы доверяете участникам, способным менять GitHub Actions.

Для ручного контроля откройте `openwiki/index.md` или вкладку Actions. Актуальная локальная копия опубликованной Wiki хранится в `~/.local/share/openwiki-mac/projects/<владелец>/<репозиторий>/latest/openwiki/`.

# ApiGuard

**EN** — CLI tool for secure, centralized storage and use of LLM provider API keys on Unix systems.

**RU** — CLI-утилита для безопасного централизованного хранения и использования API-ключей LLM-провайдеров на Unix-системах.

---

## English

### Features

- 🔐 **Centralized key store** with access separation
- 👥 **Granular control** — key owners (admins) and users
- 🏷️ **Tags** for organizing and filtering keys
- 🚀 **Built-in presets** for popular providers (Anthropic, OpenAI, xAI, Qwen, DeepSeek, etc.)
- 🔄 **Secure key rotation** without exposing keys in logs
- ⚡ **Fast execution** of commands with keys via `exec`

### Installation

```bash
# Via Poetry
poetry install

# Or via pip (after building)
pip install .
```

### Quick start

#### 1. Initialization (requires root)

```bash
sudo apd init --add-user alice --add-user bob
```

This command:
- Creates the `key_owners` group
- Adds the specified users to the group
- Creates the `/var/lib/apiguard` directory with `2770` permissions

Afterward, users need to re-login or run `newgrp key_owners`.

#### 2. Adding a key

```bash
# Interactive input (secure)
apd add my_claude --endpoint anthropic

# From an environment variable
apd add my_openai --endpoint openai --key-env OPENAI_API_KEY

# From stdin
echo "sk-ant-..." | apd add my_key --endpoint anthropic --key-stdin
```

#### 3. Listing keys

```bash
# All available keys
apd list

# Filter by tags
apd list --tag production --tag critical

# JSON for scripts
apd list --format json

# Names only
apd list --format names
```

#### 4. Using keys

```bash
# Run a command with the key (available to users/admins)
apd exec my_claude -- python my_script.py

# With a model
apd exec my_claude --model claude-sonnet-4-20250514 -- curl -X POST ...

# Custom environment variables
apd exec my_key --set MY_TOKEN=key --set API_URL=endpoint -- ./script.sh
```

#### 5. Managing keys (admins only)

```bash
# Print the key value
apd print my_claude

# Rotate the key
apd rotate my_claude

# Edit metadata
apd edit my_claude --add-tag production --add-user charlie

# Remove
apd remove my_claude --yes
```

### Commands

| Command | Description | Access |
|---------|-------------|--------|
| `init` | Initial store setup | root |
| `add` | Add a new key | member |
| `list` | List keys | member |
| `show` | Details of a specific key | member |
| `edit` | Edit metadata | admin |
| `rotate` | Replace the key value | admin |
| `remove` | Delete a key | admin |
| `print` | Print the key value | admin |
| `exec` | Run a command with the key | user/admin |
| `providers` | List built-in presets | anyone |
| `tags` | Tag statistics | member |

### Built-in provider presets

- `anthropic` — Claude API
- `openai` — OpenAI API
- `xai` — xAI (Grok)
- `qwen` — Alibaba Qwen
- `deepseek` — DeepSeek
- `openrouter` — OpenRouter
- `gemini` — Google Gemini

To view all presets: `apd providers`

### Harness mappings

A harness defines which environment variables to set for a command:

- `anthropic` / `claude` → `ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`
- `openai` / `codex` / `opencode` → `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`
- `generic` — only custom variables via `--set`

By default the harness is selected automatically based on the preset.

### Security model

#### Protections

- ✅ The key value is **never** printed to stdout/stderr/logs (except the `print` command)
- ✅ Key files have `0660` permissions (owner and group only)
- ✅ The store directory is `2770` with setgid (new files inherit the group)
- ✅ The key is not passed as a command-line argument (does not appear in `ps`)
- ✅ Permissions are checked against the process's real UID (`os.getuid()`)

#### Limitations

- ❌ **Does not protect against root** — the system administrator can read everything
- ❌ **An agent running as the same user as the owner** — can call `print` or read the file directly
- ❌ `exec` does not protect against the command itself printing its environment (`env`, `printenv`)

For safe use with agents, **run the agent under a separate system user** that is only granted access via `exec`.

### Examples

#### Storing a key securely for CI/CD

```bash
# Administrator adds a key
apd add ci_claude --endpoint anthropic --tag ci --user ci_runner

# CI pipeline runs tests
apd exec ci_claude -- pytest tests/
```

#### Multiple keys for different projects

```bash
apd add project_a --endpoint anthropic --tag project-a
apd add project_b --endpoint openai --tag project-b

# Choose the right key
apd exec project_a -- ./run_a.sh
apd exec project_b -- ./run_b.sh
```

#### Rotating a compromised key

```bash
# Administrator replaces the key
apd rotate production_key

# All users automatically get the new key
apd exec production_key -- ./app
```

### Development

```bash
# Install dependencies
poetry install

# Run tests
poetry run pytest -v --cov=src/apiguard

# Type checking
poetry run mypy src/apiguard

# Linting
poetry run ruff check src tests
```

### License

[GPL-3.0-or-later](LICENSE)

---

## Русский

### Возможности

- 🔐 **Централизованное хранилище** ключей с разделением прав доступа
- 👥 **Гранулярный контроль** — владельцы ключа (admins) и пользователи (users)
- 🏷️ **Теги** для организации и фильтрации ключей
- 🚀 **Встроенные пресеты** для популярных провайдеров (Anthropic, OpenAI, xAI, Qwen, DeepSeek и др.)
- 🔄 **Безопасная ротация** ключей без их отображения в логах
- ⚡ **Быстрое выполнение** команд с ключами через `exec`

### Установка

```bash
# Через Poetry
poetry install

# Или через pip (после сборки)
pip install .
```

### Быстрый старт

#### 1. Инициализация (требует root)

```bash
sudo apd init --add-user alice --add-user bob
```

Эта команда:
- Создаёт группу `key_owners`
- Добавляет указанных пользователей в группу
- Создаёт каталог `/var/lib/apiguard` с правами `2770`

После выполнения пользователям нужно перелогиниться или выполнить `newgrp key_owners`.

#### 2. Добавление ключа

```bash
# Интерактивный ввод (безопасно)
apd add my_claude --endpoint anthropic

# Из переменной окружения
apd add my_openai --endpoint openai --key-env OPENAI_API_KEY

# Из stdin
echo "sk-ant-..." | apd add my_key --endpoint anthropic --key-stdin
```

#### 3. Просмотр ключей

```bash
# Все доступные ключи
apd list

# Фильтр по тегам
apd list --tag production --tag critical

# JSON для скриптов
apd list --format json

# Только имена
apd list --format names
```

#### 4. Использование ключей

```bash
# Запуск команды с ключом (доступно всем пользователям из users/admins)
apd exec my_claude -- python my_script.py

# С указанием модели
apd exec my_claude --model claude-sonnet-4-20250514 -- curl -X POST ...

# Кастомные переменные окружения
apd exec my_key --set MY_TOKEN=key --set API_URL=endpoint -- ./script.sh
```

#### 5. Управление ключами (только admins)

```bash
# Просмотр значения ключа
apd print my_claude

# Ротация ключа
apd rotate my_claude

# Редактирование метаданных
apd edit my_claude --add-tag production --add-user charlie

# Удаление
apd remove my_claude --yes
```

### Команды

| Команда | Описание | Права |
|---------|----------|-------|
| `init` | Первичная настройка хранилища | root |
| `add` | Добавить новый ключ | member |
| `list` | Список ключей | member |
| `show` | Детали конкретного ключа | member |
| `edit` | Изменить метаданные | admin |
| `rotate` | Заменить значение ключа | admin |
| `remove` | Удалить ключ | admin |
| `print` | Вывести значение ключа | admin |
| `exec` | Запустить команду с ключом | user/admin |
| `providers` | Список встроенных пресетов | любой |
| `tags` | Статистика по тегам | member |

### Встроенные пресеты провайдеров

- `anthropic` — Claude API
- `openai` — OpenAI API
- `xai` — xAI (Grok)
- `qwen` — Alibaba Qwen
- `deepseek` — DeepSeek
- `openrouter` — OpenRouter
- `gemini` — Google Gemini

Для просмотра всех пресетов: `apd providers`

### Harness-маппинги

Harness определяет, какие переменные окружения выставить для команды:

- `anthropic` / `claude` → `ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`
- `openai` / `codex` / `opencode` → `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`
- `generic` — только кастомные переменные через `--set`

По умолчанию harness выбирается автоматически на основе пресета.

### Модель безопасности

#### Защита

- ✅ Значение ключа **никогда** не выводится в stdout/stderr/логи (кроме команды `print`)
- ✅ Файлы ключей имеют права `0660` (только владелец и группа)
- ✅ Каталог хранилища — `2770` с setgid (новые файлы наследуют группу)
- ✅ Ключ не передаётся аргументом командной строки (не попадает в `ps`)
- ✅ Проверка прав по реальному UID процесса (`os.getuid()`)

#### Ограничения

- ❌ **Не защищает от root** — администратор системы может прочитать всё
- ❌ **Агент под тем же пользователем, что и владелец** — может вызвать `print` или прочитать файл напрямую
- ❌ `exec` не защищает от вывода окружения самой командой (`env`, `printenv`)

Для безопасного использования с агентами **запускайте агента под отдельным системным пользователем**, которому предоставлен доступ только через `exec`.

### Примеры использования

#### Безопасное хранение ключа для CI/CD

```bash
# Администратор добавляет ключ
apd add ci_claude --endpoint anthropic --tag ci --user ci_runner

# CI-пайплайн запускает тесты
apd exec ci_claude -- pytest tests/
```

#### Множественные ключи для разных проектов

```bash
apd add project_a --endpoint anthropic --tag project-a
apd add project_b --endpoint openai --tag project-b

# Выбор нужного ключа
apd exec project_a -- ./run_a.sh
apd exec project_b -- ./run_b.sh
```

#### Ротация компрометированного ключа

```bash
# Администратор меняет ключ
apd rotate production_key

# Все пользователи автоматически получают новый ключ
apd exec production_key -- ./app
```

### Разработка

```bash
# Установка зависимостей
poetry install

# Запуск тестов
poetry run pytest -v --cov=src/apiguard

# Type checking
poetry run mypy src/apiguard

# Linting
poetry run ruff check src tests
```

### Лицензия

[GPL-3.0-or-later](LICENSE)


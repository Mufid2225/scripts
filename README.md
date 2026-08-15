# devtool

Personal developer CLI toolbox — grows from real friction you encounter.

## Install

```bash
pip install -e .
```

## Usage

```bash
devtool --help
```

### Project

```bash
devtool project info <path>
devtool project tree <path> [--depth 4]
```

### Network

```bash
devtool network port <host> <port>
devtool network dns <domain>
devtool network http <url>
```

### Git

```bash
devtool git summary [path]
```

### Files

```bash
devtool files find-large <path> [--min-size 10MB] [--top 10]
devtool files duplicates <path> [--min-size 1KB]
devtool files empty <path>
devtool files stats <path>
```

### Environment

```bash
devtool env check <path>
devtool env compare <path>
```

### Web

```bash
devtool web inspect <url>
devtool web links <url> [--internal|--external]
devtool web metadata <url>
```

### Agents

```bash
devtool agents opencode
devtool agents claude
devtool agents oc-info <profile>    # study, dev, review, agent
devtool agents cc-info <provider>    # free, agent, fable, evolink
```

## Run Tests

```bash
python -m pytest tests/ -v
```

## Requirements

- Python 3.10+
- typer, rich, dnspython (auto-installed)
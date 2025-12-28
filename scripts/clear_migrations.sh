#!/bin/bash

# Настройки
BASE_DIR="src"
BACKUP_DIR="migrations_backup_$(date +%Y%m%d_%H%M%S)"

# Функция для вывода справки
show_help() {
    echo "Использование: $0 [ПАРАМЕТРЫ]"
    echo ""
    echo "Параметры:"
    echo "  -p, --path DIR     Директория с приложениями (по умолчанию: src)"
    echo "  -a, --app NAME     Очистить только указанное приложение"
    echo "  -d, --dry-run      Показать что будет удалено без фактического удаления"
    echo "  -n, --no-backup    Не создавать резервную копию"
    echo "  -c, --clean-cache  Также удалить __pycache__ директории"
    echo "  -y, --yes          Не запрашивать подтверждение"
    echo "  -h, --help         Показать эту справку"
    echo ""
}

# Парсинг аргументов
while [[ $# -gt 0 ]]; do
    case $1 in
        -p|--path)
            BASE_DIR="$2"
            shift 2
            ;;
        -a|--app)
            APP_NAME="$2"
            shift 2
            ;;
        -d|--dry-run)
            DRY_RUN=1
            shift
            ;;
        -n|--no-backup)
            NO_BACKUP=1
            shift
            ;;
        -c|--clean-cache)
            CLEAN_CACHE=1
            shift
            ;;
        -y|--yes)
            YES=1
            shift
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            echo "Неизвестный параметр: $1"
            show_help
            exit 1
            ;;
    esac
done

# Проверка существования директории
if [ ! -d "$BASE_DIR" ]; then
    echo "Ошибка: Директория '$BASE_DIR' не существует!"
    exit 1
fi

# Поиск директорий migrations
if [ -n "$APP_NAME" ]; then
    MIG_DIRS="$BASE_DIR/$APP_NAME/migrations"
else
    MIG_DIRS=$(find "$BASE_DIR" -type d -name "migrations" | grep -v __pycache__)
fi

if [ -z "$MIG_DIRS" ]; then
    echo "Директории migrations не найдены."
    exit 0
fi

# Подсчет файлов для удаления
echo "Поиск файлов миграций..."
TOTAL_FILES=0

for dir in $MIG_DIRS; do
    if [ -d "$dir" ]; then
        FILES=$(find "$dir" -name "*.py" ! -name "__init__.py" -type f)
        COUNT=$(echo "$FILES" | grep -c "\.py$" || true)
        if [ $COUNT -gt 0 ]; then
            app_name=$(basename $(dirname "$dir"))
            echo "$app_name: $COUNT файлов"
            TOTAL_FILES=$((TOTAL_FILES + COUNT))
        fi
    fi
done

if [ $TOTAL_FILES -eq 0 ]; then
    echo "Нет файлов миграций для удаления."
    exit 0
fi

echo ""
echo "Всего найдено файлов: $TOTAL_FILES"

# Подтверждение
if [ -z "$YES" ] && [ -z "$DRY_RUN" ]; then
    read -p "Продолжить удаление? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Отменено."
        exit 0
    fi
fi

# Создание резервной копии
if [ -z "$NO_BACKUP" ] && [ -z "$DRY_RUN" ]; then
    echo "Создание резервной копии..."
    mkdir -p "$BACKUP_DIR"
    
    for dir in $MIG_DIRS; do
        if [ -d "$dir" ]; then
            app_name=$(basename $(dirname "$dir"))
            backup_app_dir="$BACKUP_DIR/$app_name/migrations"
            mkdir -p "$backup_app_dir"
            
            # Копируем файлы миграций
            find "$dir" -name "*.py" ! -name "__init__.py" -type f -exec cp {} "$backup_app_dir/" \;
            
            # Копируем __init__.py если существует
            if [ -f "$dir/__init__.py" ]; then
                cp "$dir/__init__.py" "$backup_app_dir/"
            fi
        fi
    done
    echo "Резервная копия создана: $BACKUP_DIR"
fi

# Удаление файлов
echo ""
echo "Удаление файлов миграций..."

DELETED=0
for dir in $MIG_DIRS; do
    if [ -d "$dir" ]; then
        FILES=$(find "$dir" -name "*.py" ! -name "__init__.py" -type f)
        
        for file in $FILES; do
            if [ -n "$DRY_RUN" ]; then
                echo "[DRY RUN] Будет удалён: $file"
            else
                rm "$file"
                echo "Удалён: $file"
            fi
            DELETED=$((DELETED + 1))
        done
    fi
done

# Очистка __pycache__
if [ -n "$CLEAN_CACHE" ]; then
    echo ""
    echo "Очистка __pycache__ директорий..."
    
    for dir in $MIG_DIRS; do
        pycache_dir="$dir/__pycache__"
        if [ -d "$pycache_dir" ]; then
            if [ -n "$DRY_RUN" ]; then
                echo "[DRY RUN] Будет удалена директория: $pycache_dir"
            else
                rm -rf "$pycache_dir"
                echo "Удалена директория: $pycache_dir"
            fi
        fi
    done
fi

echo ""
echo "Готово! Удалено файлов: $DELETED"
if [ -n "$BACKUP_DIR" ] && [ -d "$BACKUP_DIR" ] && [ -z "$DRY_RUN" ]; then
    echo "Резервная копия сохранена в: $BACKUP_DIR"
fi

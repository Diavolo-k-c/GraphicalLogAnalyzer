from datetime import datetime
import os


class LogAnalyzer:
    def __init__(self, path: str, search_text: str):
        self.path = path
        self.search_text = search_text

    @staticmethod
    def read_file(path: str) -> str:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except (OSError, UnicodeDecodeError):
            return ""

    @staticmethod
    def split_into_blocks(text: str) -> dict:
        blocks = {}
        date_format = "%Y-%m-%d %H:%M:%S.%f"
        date_length = 23
        last_time = None

        for line in text.split("\n"):
            if not line.strip():
                continue
            try:
                block_start = datetime.strptime(line[:date_length], date_format)
                last_time = block_start
                blocks.setdefault(block_start, []).append(line[date_length:].strip())
            except ValueError:
                if last_time is not None:
                    blocks[last_time].append(line.strip())
        return blocks

    @staticmethod
    def get_context(block_text: str, search_text: str, words: int = 5) -> str:
        pos = block_text.find(search_text)
        before = block_text[:pos].split()[-words:]
        after = block_text[pos + len(search_text):].split()[:words]
        return f"...{' '.join(before)} ->{search_text}<- {' '.join(after)}..."

    def search_into_blocks(self, blocks: dict, file_name: str) -> list:
        results = []
        for time, lines in blocks.items():
            block_text = "\n".join(lines)
            if self.search_text in block_text:
                results.append({
                    "file": file_name,
                    "time": time,
                    "context": self.get_context(block_text, self.search_text),
                })
        return results

    # собираем список файлов, в которых будем искать
    def get_files(self) -> list:
        if not os.path.exists(self.path):
            raise FileNotFoundError("Не удалось перейти по указанному пути")

        files_path = []
        if os.path.isfile(self.path):
            files_path.append(self.path)
        else:
            for root, _, filenames in os.walk(self.path):
                for name in filenames:
                    # в папке берём только логи, а не видео, картинки и т.д.
                    if name.lower().endswith((".log", ".txt")):
                        files_path.append(os.path.join(root, name))
        return files_path

    def run(self) -> list:
        final_results = []
        for file in self.get_files():
            content = self.read_file(file)
            if not content:
                continue
            blocks = self.split_into_blocks(content)
            final_results += self.search_into_blocks(blocks, file)
        return final_results

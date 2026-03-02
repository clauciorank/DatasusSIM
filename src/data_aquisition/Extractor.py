import os
from pathlib import Path
from datetime import datetime
from pysus.ftp.databases.sim import SIM


class SIMPipeline:
    def __init__(self, base_path: str, states: list = None):
        """
        :param base_path: Caminho da pasta onde os arquivos serão salvos.
        :param states: Lista de UFs (ex: ['SP', 'RJ']). Se None, baixa todos.
        """
        self.base_path = Path(base_path)
        self.states = states or self._get_all_states()
        self.years = self._get_last_n_years(10)
        self.sim = SIM().load()

        # Cria a pasta base se não existir
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _get_all_states(self):
        return [
            'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA',
            'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN',
            'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO'
        ]

    def _get_last_n_years(self, n):
        current_year = datetime.now().year
        return list(range(current_year - n, current_year + 1))

    def check_and_download(self):
        print(f"Iniciando verificação para os estados: {self.states}")
        print(f"Anos analisados: {self.years}\n")

        for uf in self.states:
            for year in self.years:
                try:
                    # Busca metadados dos arquivos disponíveis
                    files = self.sim.get_files(group="CID10", uf=uf, year=year)

                    for remote_file in files:
                        self._process_file(remote_file)

                except Exception as e:
                    print(f"Erro ao processar {uf} - {year}: {e}")

    def _process_file(self, remote_file):
        """Lógica de comparação de data e download"""
        file_name = remote_file.name
        local_file_path = self.base_path / f'{file_name}.parquet'

        # Obtém metadados do arquivo remoto (inclui data de modificação)
        remote_info = self.sim.describe(remote_file)
        remote_date = remote_info['last_update']  # Data de modificação no servidor

        should_download = False

        if not local_file_path.exists():
            print(f"[NOVO] {file_name} não encontrado. Baixando...")
            should_download = True
        else:
            # Verifica se o arquivo remoto é mais recente que o local
            local_mtime = datetime.fromtimestamp(local_file_path.stat().st_mtime)
            if datetime.strptime(remote_date, '%Y-%m-%d %I:%M%p') > local_mtime:
                print(f"[ATUALIZAÇÃO] {file_name} remoto é mais recente. Substituindo...")
                should_download = True
            else:
                print('Arquivo já baixado e atualizado nada a fazer')

        if should_download:
            remote_file.download(local_dir = self.base_path)

if __name__ == '__main__':
    SIMPipeline(
        base_path =  '../../data/raw/',
        states = ['PR']
    ).check_and_download()
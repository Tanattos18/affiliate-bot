# Como Contribuir

## Fork e Clone

```bash
# Fork no GitHub
# Clone seu fork
git clone https://github.com/SEU_USUARIO/affiliate-bot.git
cd affiliate-bot
```

## Configuração do Ambiente

```bash
# Criar ambiente virtual
python -m venv .venv

# Ativar (Windows)
.venv\Scripts\activate

# Instalar dependências
pip install -r requirements.txt

# Copiar configuração
cp .env.example .env
# Edite o .env com suas credenciais de teste
```

## Fazendo Alterações

1. Crie uma branch para sua feature:
   ```bash
   git checkout -b feature/minha-nova-feature
   ```

2. Faça suas alterações e commite:
   ```bash
   git add .
   git commit -m "feat: descrição da alteração"
   ```

3. Teste localmente:
   ```bash
   python scheduler.py --once --dry-run
   ```

4. Envie para seu fork:
   ```bash
   git push origin feature/minha-nova-feature
   ```

5. Crie um Pull Request

## Padrões de Código

- Use snake_case para variáveis e funções
- Docstrings em inglês para funções públicas
- Mantenha兼容性 com Python 3.10+
- Não faça scraping de sites sem API oficial

## Issues

- Use labels apropriadas (bug, feature, enhancement)
- Forneça passos reproduzíveis para bugs
- Screenshots são bem-vindos para problemas de UI
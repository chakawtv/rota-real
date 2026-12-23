# Rota Real

**Simulador experimental de direção em ruas reais, com visão de cima.**  
*Experimental top-down driving simulator using real-world streets.*

Projeto pessoal de Phillipe Gomes Pessoa ([@chakawtv](https://github.com/chakawtv)), desenvolvido com apoio de inteligência artificial. O objetivo é explorar a integração de dados geográficos, simulação e interfaces interativas para computador e celular.

## Português

### Funcionalidades presentes no código

- Ruas baseadas em dados do OpenStreetMap, com mapa de teste de Belo Horizonte.
- Navegação simulada por GPS, sinalização de trânsito e indicação de velocidade.
- Interface de jogo com controles por toque e teclado.
- Service worker para cache de recursos e tentativa de funcionamento offline após carregamento.
- Ferramentas Python para preparação de dados de mapas e pistas.
- Scripts de teste e workflows de automação no GitHub Actions.

### Tecnologias

HTML, CSS, JavaScript, Canvas, Python, OpenStreetMap, Service Worker e GitHub Actions.

### Como explorar

Abra `index.html` em um servidor web local ou pela publicação do projeto no GitHub Pages, se estiver ativa. Para testar o service worker, utilize localhost ou HTTPS. A ferramenta `tools/bake.py` prepara o mapa de teste, também utilizado pelo workflow de download do mapa de BH.

### Experiência do usuário

A proposta explora hierarquia visual, feedback durante a direção, navegação por instruções de rota e controles adaptados a diferentes dispositivos. São escolhas de interface de um projeto pessoal, não resultados comprovados de pesquisa formal com usuários.

### Estado e limitações

Projeto experimental em desenvolvimento. A compatibilidade entre dispositivos, a precisão dos mapas, o modo offline e a jogabilidade ainda precisam de validação sistemática. A presença de scripts de teste não significa que todos os testes tenham sido executados ou aprovados.

Dados e recursos de terceiros têm suas próprias condições de uso; consulte os avisos e arquivos de licença disponíveis no repositório. Dados cartográficos: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

## English

Rota Real is a personal experimental web driving simulator. It combines real street data, simulated navigation, traffic feedback and touch/keyboard controls. The repository includes Python map preparation tools, a service worker, test scripts and GitHub Actions workflows.

The project explores interface usability and AI-assisted software development. It is not a production navigation system; device compatibility, offline behavior and game mechanics still require systematic validation.

## Autor / Author

Phillipe Gomes Pessoa — profissional de TI e estudante de Inteligência Artificial Aplicada.

[GitHub](https://github.com/chakawtv) · [LinkedIn](https://www.linkedin.com/in/phillipe-gomes-pessoa-6815aa103)

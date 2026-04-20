# CineMatch

Sistema de recomendação de filmes, utilizando redes neurais. Esse é um projeto de aprendizado, um dos exercícios da pós graduação de engenharia de soiftware com IA aplicada da UNIPDS. Originalmente o conteúdo é apresentado em javascript com `TensorFlow.js`, porém eu decidi aplicar os conceitos em uma projeto Django com Python, já que python é minha principal linguagem do dia a dia.

## Rodando o projeto

Antes de rodar o projeto é necessário iniciar o banco de dados e carregar dados de teste. Para isso, rode o seguinte no terminal:

```zsh
uv sync

uv run python manage.py migrate

uv run python manage.py load_movies

uv run python manage.py runserver
```

Depois abra o navegador no caminho `http://localhost:8000`

Crie alguns usuários e marque alguns filmes como assistidos, esses serão os dados iniciais onde a rede neural irá ser treinada para a recomendação. Depois, clique no botão para treinar o modelo. A partir de agora o botão de recomendação passará a funcionar e mostrar os filmes recomendados para o usuário.

Os critérios de recomendação se baseam nos gêneros mais assistidos pelo usuário, pelos atores do eleco de filme, a nota geral (IMDB), classificação indicativa, o sexo do usuário, o ano de lançamento de filme, a idade do usuário e também o estado onde o usuário vive.
# Finanças em Dia

Aplicação web de controle financeiro pessoal, em português, construída com Python, Flet e Supabase. A estrutura separa interface, regras de negócio e acesso a dados em `views/`, `controllers/` e `models/`.

## Funcionalidades

- Cadastro, login e logout com Supabase Auth; senha nunca é armazenada pela aplicação.
- Redefinição de senha no app com verificação do link copiado ou código OTP enviado pelo Supabase.
- Painel com saldo, receitas, despesas e lista filtrável de lançamentos.
- Cadastro, edição e exclusão protegida de categorias de receita ou despesa; edição do perfil.
- Lançamentos com descrição, valor, data, categoria e observações; edição e exclusão com confirmação.
- Validação de entrada e mensagens genéricas para erros inesperados.
- Três tabelas relacionadas: `profiles`, `categories` e `transactions`, isoladas por usuário com RLS.

## Executar localmente

1. Crie um projeto no Supabase e execute [`supabase/schema.sql`](supabase/schema.sql) no SQL Editor.
2. Em **Authentication → Sign In / Providers → Email**, mantenha e-mail/senha habilitado. Para este projeto de aula, se quiser liberar acesso assim que a pessoa criar a conta, desligue **Confirm email** e salve. Com essa opção desligada, o Supabase cria a sessão no cadastro e o app abre o painel imediatamente. Em produção, mantenha a confirmação ligada.
3. Se a confirmação estiver ligada, configure **Authentication → URL Configuration → Site URL** como `http://localhost:8080` e adicione `http://localhost:8080/**` em Redirect URLs. A URL do link de confirmação é configurada pelo app para voltar à porta 8080, não à 3000.
4. Copie a URL do projeto e a chave **anon/publicável** de **Settings → API**. Nunca use a chave `service_role` ou uma chave secreta.
5. Duplique `.env.example` para `.env` e preencha `SUPABASE_URL`, `SUPABASE_KEY` e `APP_URL` (`http://localhost:8080` no computador local).
6. No terminal, crie o ambiente virtual, instale as dependências e inicie o app:

	```sh
	python3 -m venv .venv
	source .venv/bin/activate
	pip install -r requirements.txt
	python main.py
	```

	A aplicação fica disponível no endereço local exibido pelo Flet (por padrão, porta 8080).

Se desligar **Confirm email**, o SMTP e o botão de reenvio não são necessários para novos cadastros. Contas já criadas enquanto a confirmação estava ligada podem continuar pendentes: confirme-as no painel **Authentication → Users** ou use uma conta nova após desligar a opção. Se mantiver confirmação ligada, reenvie o link e abra o e-mail mais recente.

Para recuperar uma senha, clique em **Esqueci minha senha** no app, informe o e-mail e solicite a recuperação. No e-mail mais recente, use o botão direito sobre **Redefinir senha** → **Copiar endereço do link**; cole o link no app sem abri-lo, valide-o e defina a nova senha. O formulário também aceita um código OTP de 6 dígitos se o template do Supabase estiver configurado para enviá-lo.

**Entrega de e-mails:** o SMTP padrão do Supabase é limitado para testes: só envia para endereços autorizados na equipe do projeto e tem limite baixo (atualmente 2 mensagens por hora). Para receber confirmações em outros endereços, configure um provedor SMTP personalizado nas configurações de Auth do Supabase. O botão de reenvio mantém a resposta genérica por segurança; falhas técnicas sem dados pessoais são registradas no terminal do app.

Exemplo com Resend: verifique um domínio que você controla no Resend e crie uma API key. No Supabase, abra **Authentication → Emails → SMTP Settings**, habilite SMTP personalizado e informe um remetente desse domínio (por exemplo, `no-reply@seu-dominio`), nome `Finanças em Dia`, host `smtp.resend.com`, porta `465`, usuário `resend` e a API key como senha. Salve e aguarde a verificação DNS do domínio. **Não coloque essa API key em `.env`, no código ou no chat**; ela é diferente da chave pública do Supabase. Consulte o [guia oficial de integração Resend/Supabase](https://resend.com/docs/send-with-supabase-smtp).

O arquivo `.env` já está no `.gitignore`. Não envie credenciais ao GitHub. Em hospedagem, configure as mesmas variáveis no painel seguro do serviço.

## Publicar no Render

1. Publique o repositório no GitHub. O `.gitignore` exclui `.env` e `.venv`; confira que o arquivo `.env` não foi incluído.
2. No Render, crie um **Web Service** conectado ao repositório. `render.yaml` informa o comando de build (`pip install -r requirements.txt`) e inicialização (`python main.py`).
3. No painel do serviço, configure `SUPABASE_URL`, `SUPABASE_KEY` e `APP_URL` como variáveis privadas, usando somente a chave pública anon/publishable e a URL pública que o Render atribuir ao serviço. O Render fornece a porta por `PORT`; `.python-version` fixa Python 3.13.3.
4. Configure `APP_URL` com o endereço público do serviço e adicione esse endereço em **Authentication → URL Configuration → Redirect URLs** do Supabase.
5. Após o deploy, abra o link público em uma janela anônima e teste cadastro, login, lançamentos, logout e isolamento entre duas contas.

## Segurança

- O app exige sessão para mostrar o painel e todos os acessos ao banco passam pelas políticas de Row Level Security em [`supabase/schema.sql`](supabase/schema.sql).
- Cada tabela de dados contém vínculo ao usuário autenticado. As policies restringem operações por `auth.uid()` e impedem relacionar lançamento a categoria de outra pessoa.
- Validação de valores ocorre na aplicação e também por constraints no banco.
- A chave pública é destinada a clientes Supabase; RLS é indispensável. Nunca coloque chaves secretas ou `service_role` no código, `.env.example`, imagens ou repositório.

## Teste de usabilidade antes da entrega

Peça para alguém que não participou do desenvolvimento registrar uma conta, criar categorias, incluir e editar uma receita e uma despesa e encontrar o saldo. Observe onde a pessoa hesita; pergunte o que foi difícil ou confuso e ajuste rótulos, botões ou mensagens antes de gravar o vídeo de apresentação de 5 a 10 minutos.

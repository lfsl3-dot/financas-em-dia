# Finanças em Dia — instruções do projeto

- Aplicação Python com Flet e arquitetura MVC (`models/`, `controllers/`, `views/`).
- Banco de dados e autenticação são providos pelo Supabase; alterações de schema devem manter RLS ativo.
- Nunca introduza a chave `service_role` nem segredos no código. Use `SUPABASE_URL` e `SUPABASE_KEY` do ambiente.
- Preserve as políticas RLS por proprietário (`auth.uid()`) e valide dados antes de persistir.
- Interface e mensagens voltadas ao usuário devem permanecer em português.
- Para rodar localmente, instale `requirements.txt`, configure `.env` com base em `.env.example` e execute `python main.py`.

# Exemplos de API

## Registro e login

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://localhost:8000/api/v1/auth/register `
  -ContentType "application/json" `
  -Body '{"email":"admin@devbuilder.local","password":"devbuilder123"}'
```

```powershell
$login = Invoke-RestMethod `
  -Method Post `
  -Uri http://localhost:8000/api/v1/auth/login `
  -ContentType "application/json" `
  -Body '{"email":"admin@devbuilder.local","password":"devbuilder123"}'

$token = $login.access_token
```

## Criar projeto

```powershell
$project = Invoke-RestMethod `
  -Method Post `
  -Uri http://localhost:8000/api/v1/projects `
  -Headers @{ Authorization = "Bearer $token" } `
  -ContentType "application/json" `
  -Body '{"name":"Projeto MVP"}'
```

## Gerenciar membros (owner)

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri "http://localhost:8000/api/v1/projects/$($project.id)/members" `
  -Headers @{ Authorization = "Bearer $token" } `
  -ContentType "application/json" `
  -Body '{"email":"colaborador@devbuilder.local","role":"editor"}'
```

```powershell
Invoke-RestMethod `
  -Method Get `
  -Uri "http://localhost:8000/api/v1/projects/$($project.id)/members" `
  -Headers @{ Authorization = "Bearer $token" }
```

## Chat com orquestrador

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://localhost:8000/api/v1/ai/chat `
  -Headers @{ Authorization = "Bearer $token" } `
  -ContentType "application/json" `
  -Body '{
    "project_id": 1,
    "purpose": "debugging",
    "messages": [
      {"role": "system", "content": "Voce e um engenheiro senior."},
      {"role": "user", "content": "Explique como corrigir este erro."}
    ],
    "max_tokens": 800,
    "temperature": 0.2
  }'
```

## Execucao Python em sandbox

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://localhost:8000/api/v1/sandbox/python `
  -Headers @{ Authorization = "Bearer $token" } `
  -ContentType "application/json" `
  -Body '{"project_id":1,"code":"print(\"hello from sandbox\")"}'
```

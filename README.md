# 🎮 FF Combat Tracker

Um gerenciador de combate em tempo real para RPGs, desenvolvido em Python com Tkinter. Permite controlar combatentes, rastrear HP/MP, gerenciar condições e manter um histórico detalhado de todas as ações.

## ✨ Funcionalidades Principais

- **Criação de Combates**: Setup intuitivo de combatentes organizados por grupos (Heróis/Inimigos, etc)
- **Gerenciamento de Iniciativa**: Ordenação automática por iniciativa com visualização em tempo real
- **Sistema de Saúde**: Controle de HP/MP com barras visuais coloridas
  - Verde: Saudável (>25%)
  - Amarelo: Ferido (10-25%)
  - Vermelho: Crítico (<10%)
- **Condições Dinâmicas**: Adicione status e efeitos que decrescem automaticamente a cada rodada
- **Novo Combatente Mid-Combat**: Adicione heróis/inimigos durante o combate
- **Sistema de Itens**: Registre itens usados no histórico
- **Histórico Completo**: Log de todas as ações com timestamps
- **Persistência**: Salve combates em JSON e exporte logs em TXT
- **Interface Intuitiva**: 
  - Painel esquerdo com grupos de combatentes em colunas scrolláveis
  - Painel direito com ordem de iniciativa das próximas 25 rodadas
  - Controles flutuantes (não-fecháveis) com 9 botões de ação
  - Log de histórico em tempo real

## 🚀 Como Usar

1. Execute o programa:
```bash
python Combattracker.py
```

2. **Novo Combate**: Configure combatentes e grupos
3. **Controles Disponíveis**:
   - **HP!** - Aplicar dano ou cura
   - **MP!** - Gastar ou recuperar mana
   - **Iniciativa** - Modificar iniciativa de combatente
   - **Item** - Registrar uso de item
   - **Condição** - Adicionar status/efeito
   - **Novo Combatente** - Adicionar durante o combate
   - **Passar Turno** - Avançar para próximo combatente
   - **Salvar Combate** - Persistir estado em JSON
   - **Finalizar Combate** - Exportar log em TXT

## 📋 Requisitos

- Python 3.10+
- Tkinter (incluído na maioria das instalações Python)

## 🛠️ Estrutura

```
Combattracker.py
├── Combatant          # Modelo de combatente
├── CombatManager      # Gerenciador de estado
├── StartupWindow      # Menu inicial
├── NewCombatWindow    # Setup de combate
└── CombatUI           # Interface principal
```

## 💾 Formato de Dados

Combates são salvos em JSON com estrutura:
```json
{
  "combatants": [...],
  "turn_index": 0,
  "round": 1,
  "log_entries": [...]
}
```

## 🎯 Status

✅ Funcional - Sistema estável com suporte completo a combates multigrupo

---

*Desenvolvido para facilitar a condução de combates em mesas de RPG*

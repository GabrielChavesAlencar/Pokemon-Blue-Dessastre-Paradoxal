module PaldeaOpeningAcademy
  S=PaldeaOpeningTeamStar
  A=S::A
  F=S::F
  MAP=8031
  DOORS={8002=>"Paldea: front door of the Academy [QA]",
         8031=>"Paldea: return to the Academy stairway [QA]"}.freeze
  LOBBY="Paldea: Nemona welcomes you to the Academy [QA]".freeze
  WELCOME="paldea_academy_welcome".freeze
  COVE=PaldeaOpeningCove
  EDITIONS={KORAIDON=>"Naranja",MIRAIDON=>"Uva"}.freeze

  def self.door_ready?(global,map,event,id)
    map && F.owner?(map,event,id,DOORS[map.map_id]) && S.finished?(global)
  end

  def self.on_door?(id,event)
    return true if door_ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("Conclua a cena da Equipe Star antes de entrar na Academia.")
    false
  end

  def self.edition(global)
    EDITIONS[COVE.companion(global)]
  end

  def self.welcomed?(global)
    S.finished?(global) && A.current_state(global)[WELCOME]==true
  end

  def self.welcome(global:,map:,event:,id:,say:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,LOBBY)
    return :star_required unless S.finished?(global)
    return :already_welcomed if welcomed?(global)
    school=edition(global)
    return :missing_edition unless school
    rows=A.current_state(global)
    return :pending unless say.call(school)==true && A.current_state(global)==rows
    global.instance_variable_set(A::STORE,rows.merge(WELCOME=>true).freeze)
    :welcomed
  end

  def self.on_nemona(id,event)
    welcome(global:$PokemonGlobal,map:$game_map,event:event,id:id,say:->(school) {
      pbMessage("Nemona: Bem-vindo à Academia #{school}! Aqui no saguão você pode se inscrever para as aulas.")
      pbMessage("Nemona: Vou contar ao diretor Clavell o que aconteceu com a Equipe Star e com a Penny. A turma 1-A vai começar.")
      true
    })
  end
end

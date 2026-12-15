# Physical story bindings for the isolated approved-map QA corridor.
# Until a regional start option exists, the edition prompt belongs to QA only.
module PaldeaOpeningCovePath
  V=PaldeaOpeningCove
  A=V::A
  F=V::F
  C=V::C
  DESCENT="Paldea: cliff discovery [QA]".freeze
  RETREAT="Paldea: temporary cove return [QA]".freeze
  THRESHOLDS={8028=>"Paldea: lower mouth to Inlet Grotto [QA]",
              8029=>"Paldea: lower mouth to Poco Path [QA]"}.freeze
  CHOICES=["Scarlet (Koraidon)","Violet (Miraidon)","Agora não"].freeze

  def self.bind_edition(global,edition,available)
    return false unless C.finished?(global)
    rows=A.current_state(global)
    candidate=V::VARIANTS[edition]
    return false unless candidate && available.call(candidate)
    return rows[V::VERSION]==edition if rows.key?(V::VERSION)
    global.instance_variable_set(A::STORE,rows.merge(V::VERSION=>edition).freeze)
    true
  end

  def self.owned?(map,event,id,name)
    map && F.owner?(map,event,id,name)
  end

  def self.descend?(id,event)
    map=$game_map
    global=$PokemonGlobal
    return false unless map && map.map_id==V::MAP && owned?(map,event,id,DESCENT)
    unless C.finished?(global)
      pbMessage("Volte para falar com Nemona antes de investigar o barulho.")
      return false
    end
    actors=map.events.select { |_,actor| actor.name==V::NAME }.to_a
    return false unless actors.length==1
    actor_id,=actors.first
    edition=A.current_state(global)[V::VERSION]
    if edition.nil?
      index=pbMessage("Qual versão você quer testar nesta história de Paldea?",CHOICES,3)
      return false unless index==0 || index==1
      edition=%w[scarlet violet][index]
    end
    unless bind_edition(global,edition,->(species) { GameData::Species.exists?(species) })
      pbMessage("O companheiro desta versão não está disponível nesta cópia de teste.")
      return false
    end
    $game_self_switches[[V::MAP,actor_id,"A"]]=(edition=="scarlet")
    $game_self_switches[[V::MAP,actor_id,"B"]]=(edition=="violet")
    map.need_refresh=true
    pbMessage("Um grito ecoa da enseada. Ao se aproximar, você escorrega pelo barranco.")
    true
  end

  def self.retreat?(id,event)
    map=$game_map
    return false unless map && map.map_id==V::MAP && owned?(map,event,id,RETREAT) &&
                        C.finished?($PokemonGlobal) && V.companion($PokemonGlobal)
    pbMessage("Voltar à trilha por enquanto? (Cópia de teste)",["Sim","Não"],2)==0
  end

  def self.contact(id,event)
    return :wrong_owner unless $game_map && $game_map.map_id==V::MAP &&
                               owned?($game_map,event,id,V::NAME)
    return :tutorial_required unless C.finished?($PokemonGlobal)
    F.register_lunch
    result=V.contact(global:$PokemonGlobal,bag:$bag,map:$game_map,event:event,id:id,
      edition:nil,species_available:->(species) { GameData::Species.exists?(species) },
      accept:->(species) {
        name=GameData::Species.get(species).name
        pbMessage("#{name} parece sem forças. Oferecer o sanduíche da Mãe?",["Sim","Não"],2)==0
      })
    case result
    when :fed
      pbMessage("O Pokémon come o sanduíche, recupera as forças e segue em direção à gruta.")
    when :missing_sandwich
      pbMessage("O sanduíche da Mãe não está na Bolsa.")
    end
    result
  end

  def self.mouth_ready?(global,map,event,id)
    map && owned?(map,event,id,THRESHOLDS[map.map_id]) && V.fed?(global)
  end

  def self.mouth?(id,event)
    return true if mouth_ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("A passagem ainda está fechada.")
    false
  end
end

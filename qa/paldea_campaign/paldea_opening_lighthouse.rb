# Arven outside the lighthouse and Nemona above it, on the approved Poco art.
module PaldeaOpeningLighthouse
  R=PaldeaOpeningArven
  F=R::F
  A=R::A
  MAP=R::MAP
  FLAG="PaldeaOpeningArvenQA".freeze
  TOP="Paldea: ladder up to lighthouse lookout [QA]".freeze
  DOWN="Paldea: ladder down from lighthouse lookout [QA]".freeze
  NEMONA="Paldea: Nemona lighthouse lookout [QA]".freeze
  VIEWED="poco_nemona_lighthouse_seen".freeze

  def self.register_arven(types,asset_available)
    return false unless asset_available.call(R::TYPE)
    if types.exists?(R::TYPE)
      old=types.get(R::TYPE)
      return old.real_name=="Rival" && old.gender==0 && old.base_money==60 && old.flags.include?(FLAG)
    end
    types.register({id:R::TYPE,real_name:"Rival",gender:0,base_money:60,skill_level:30,flags:[FLAG]})
    true
  end

  def self.on_arven(id,event)
    return :wrong_owner unless live_owner?($game_map,event,id,R::NAME)
    return :ledge_required unless R::L.complete?($PokemonGlobal)
    return :missing_actor unless register_arven(GameData::TrainerType,->(k) {
      pbResolveBitmap("Graphics/Trainers/#{k}") && pbResolveBitmap("Graphics/Characters/trainer_#{k}")
    })
    unless A.current_state($PokemonGlobal)[R::WIN]==true
      kind=R::V.companion($PokemonGlobal)
      name=GameData::Species.get(kind).name
      pbMessage("Arven: Esse é #{name}. Se quer cuidar dele, mostre o que você consegue fazer numa batalha.")
    end
    R.on_interact(id,event)
  end

  def self.live_owner?(map,event,id,name)
    map && map.map_id==MAP && F.owner?(map,event,id,name)
  end

  def self.climb_ready?(global,map,event,id,name)
    [TOP,DOWN].include?(name) && live_owner?(map,event,id,name) && R.finished?(global)
  end

  def self.climb_up?(id,event)
    climb_ready?($PokemonGlobal,$game_map,event,id,TOP) &&
      pbMessage("Subir ao mirante do farol?",["Sim","Não"],2)==0
  end

  def self.climb_down?(id,event)
    climb_ready?($PokemonGlobal,$game_map,event,id,DOWN) &&
      pbMessage("Descer pela escada?",["Sim","Não"],2)==0
  end

  def self.view(global:,map:,event:,id:,narrate:)
    return :wrong_owner unless live_owner?(map,event,id,NEMONA)
    return :arven_required unless R.finished?(global)
    before=A.current_state(global)
    return :already_viewed if before[VIEWED]==true
    return :pending unless narrate.call==true && A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(VIEWED=>true).freeze)
    :viewed
  end

  def self.viewed?(global)
    R.finished?(global) && A.current_state(global)[VIEWED]==true
  end

  def self.on_nemona(id,event)
    view(global:$PokemonGlobal,map:$game_map,event:event,id:id,narrate:-> {
      pbMessage("Nemona: Olhe para o norte! Lá estão Mesagoza e a Academia.")
      pbMessage("Nemona: Vamos pela Província Sul e paramos em Los Platos primeiro.")
      true
    })
  end
end

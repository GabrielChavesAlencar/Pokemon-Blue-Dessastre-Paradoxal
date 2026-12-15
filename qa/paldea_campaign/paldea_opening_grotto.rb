# Grotto story order in the approved map. The Houndoom confrontation is a
# rescue scene, never a winnable battle, capture, reward or early mount grant.
module PaldeaOpeningGrotto
  V=PaldeaOpeningCove
  A=V::A
  F=V::F
  MAP=8029
  FIELD="inlet_grotto_story_phase".freeze
  ROLES=[
    "Paldea: guide breaks first rock [QA]",
    "Paldea: guide disperses Houndour [QA]",
    "Paldea: guide breaks second rock [QA]",
    "Paldea: Houndoom rescue [QA]"
  ].map(&:freeze).freeze

  def self.record(global:,map:,event:,id:,index:,scene:)
    return :wrong_owner unless map && map.map_id==MAP && index.is_a?(Integer) &&
                               index>=0 && F.owner?(map,event,id,ROLES[index])
    return :cove_required unless V.fed?(global)
    return :busy if @inside
    rows=A.current_state(global)
    phase=rows.fetch(FIELD,0)
    return :invalid_phase unless phase.is_a?(Integer) && (0..ROLES.length).include?(phase)
    return :already_seen if index<phase
    return :earlier_scene_required unless index==phase
    @inside=true
    begin
      return :pending unless scene.call(index,V.companion(global))==true
      return :state_changed unless A.current_state(global)==rows
      global.instance_variable_set(A::STORE,rows.merge(FIELD=>phase+1).freeze)
      :advanced
    ensure
      @inside=false
    end
  end

  def self.rescued?(global)
    V.fed?(global) && A.current_state(global)[FIELD]==ROLES.length
  end

  def self.show(index,species)
    return false unless GameData::Species.exists?(species)
    name=GameData::Species.get(species).name
    lines=[
      "#{name} parte a rocha e olha para trás, esperando por você.",
      "Um grupo de Houndour cerca a passagem. O rugido de #{name} faz o grupo recuar.",
      "#{name} parte outra rocha, abrindo caminho para a próxima câmara.",
      "Um Houndoom encurrala você! Antes que seu Pokémon consiga atacar, #{name} salta para protegê-lo."
    ]
    pbMessage(lines.fetch(index))
    true
  end

  def self.on_interact(index,id,event)
    outcome=record(global:$PokemonGlobal,map:$game_map,event:event,id:id,index:index,scene:method(:show))
    if outcome==:advanced || outcome==:already_seen
      $game_self_switches[[$game_map.map_id,id,"A"]]=true
      $game_map.need_refresh=true
    end
    outcome
  end
end

# Scene actor setup is opt-in and map-local.
module PaldeaOpeningStarField
  S=PaldeaOpeningTeamStar
  A=S::A
  F=S::F
  FLAG="PaldeaStaircaseRecruitQA".freeze
  PENNY="Paldea: Penny before the Academy [QA]".freeze
  def self.active_owner?(map,event,id,phase)
    map && map.map_id==S::MAP && phase.is_a?(Integer) && (0..2).cover?(phase) &&
      F.owner?(map,event,id,S::NPC[phase])
  end
  def self.register(phase,types,art)
    return false unless S::TYPES.key?(phase)
    type=S::TYPES.fetch(phase)
    gender=phase==0 ? 1 : 0
    return false unless art.call(type)
    if types.exists?(type)
      t=types.get(type)
      return t.real_name=="Equipe Star" && t.gender==gender && t.flags.include?(FLAG)
    end
    types.register({id:type,real_name:"Equipe Star",gender:gender,base_money:52,skill_level:26,flags:[FLAG]})
    true
  end
  def self.hide(event_id)
    $game_self_switches[[S::MAP,event_id,"A"]]=true
    $game_map.need_refresh=true
  end
  def self.on_actor(phase,id,event)
    return :wrong_owner unless active_owner?($game_map,event,id,phase)
    state=A.current_state($PokemonGlobal)
    current=state.fetch(S::STEP,0)
    if phase==current && S::G.ready?($PokemonGlobal) && S::TYPES.key?(phase)
      return :missing_actor unless register(phase,GameData::TrainerType,->(t) {
        pbResolveBitmap("Graphics/Trainers/#{t}") && pbResolveBitmap("Graphics/Characters/trainer_#{t}")
      })
      pbMessage(phase==0 ? "Recruta: Ei, não se meta no recrutamento da Equipe Star!" :
                          "Recruta: Agora é a minha vez!")
    end
    result=S.on_interact(phase,id,event)
    if [:won,:orb_ready,:already_finished].include?(result)
      hide(id)
      if S.finished?($PokemonGlobal)
        $game_map.events.each { |eid,row| hide(eid) if row.name==PENNY }
      end
    end
    result
  end
  def self.on_penny(id,event)
    return false unless $game_map && $game_map.map_id==S::MAP && F.owner?($game_map,event,id,PENNY)
    if S.finished?($PokemonGlobal)
      hide(id)
    else
      pbMessage("Penny: Eu já disse que não quero entrar na Equipe Star...")
    end
    true
  end
  def self.stair?(id,event,facing)
    labels={up:"Paldea: stairs toward the Academy [QA]",down:"Paldea: stairs back to Mesagoza plaza [QA]"}
    return false unless $game_map && $game_map.map_id==S::MAP &&
                        F.owner?($game_map,event,id,labels[facing])
    return true if S.finished?($PokemonGlobal)
    pbMessage("A Equipe Star ainda está bloqueando as escadas.")
    false
  end
end

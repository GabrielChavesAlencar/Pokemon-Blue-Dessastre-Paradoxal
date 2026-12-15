# Physical Community Center milestone; does not complete the expansion.
module PaldeaMossuiStudy
  M=PaldeaMossuiOpening
  R=PaldeaMossuiRuntime
  V=M::V
  A=M::A
  STATE="paldea.story.teal_mask.mossui_study.v1".freeze
  ITEM=:PALDEA_ROTOSTICK
  ITEM_FLAG="BluePaldeaMossuiStudy".freeze
  STAGES=[:checked_in,:rested,:briefed].freeze
  WELCOME="Responsável: Bem-vindos a Mossui! Obrigado por avisar sobre o grupo da Briar.".freeze
  REST="Responsável: A excursão começa pela manhã. Quer descansar agora?".freeze
  BACK="Briar: Quer voltar ao saguão da Academia de Paldea?".freeze
  REVISIT="Briar: Quer voltar à estrada de Kitakami?".freeze

  def self.phase(global)
    value=A.current_state(global)[STATE]
    raise ArgumentError,"Invalid Mossui study state" unless value.nil? || STAGES.include?(value)
    value
  end

  def self.owner?(map,event,id,character)
    map && map.map_id==M::MAP && character && [character.x,character.y]==R::DOORS.fetch(:caretaker).first &&
      V::F.owner?(map,event,id,R::DOORS.fetch(:caretaker).last)
  end

  def self.register_item
    stock=GameData::Item.try_get(:ROTOMCATALOG) || GameData::Item.try_get(:TOWNMAP)
    return false unless stock && stock.is_key_item?
    item=GameData::Item.try_get(ITEM)
    unless item
      GameData::Item.register(id:ITEM,real_name:"Roto-Stick",real_name_plural:"Roto-Sticks",price:0,
        pocket:stock.pocket,consumable:false,show_quantity:false,real_description:"Acessório de campo usado nas fotos das placas de Kitakami.",
        flags:["KeyItem",ITEM_FLAG])
      item=GameData::Item.try_get(ITEM)
    end
    item && item.is_key_item? && item.pocket==stock.pocket && item.flags.include?(ITEM_FLAG)
  end

  def self.progress(global:,map:,event:,id:,character:,healer:,bag:,present:,still_here:,item_available:)
    return :wrong_owner unless owner?(map,event,id,character) && still_here.call
    return :locked unless M.center_access?(global)
    previous=phase(global)
    return :complete if previous==:briefed
    return :busy if @running
    prior=A.current_state(global)
    @running=true
    begin
      target={nil=>:checked_in,checked_in: :rested,rested: :briefed}.fetch(previous)
      return :bag_unavailable if target==:briefed && (!bag || !item_available.call)
      return :party_unavailable if target==:rested && (!healer || healer.party.empty?)
      return :declined unless present.call(target)==true
      return :wrong_owner unless still_here.call && owner?(map,event,id,character) && A.current_state(global)==prior
      healer.heal_party if target==:rested
      if target==:briefed && !bag.has?(ITEM)
        return :bag_unavailable unless bag.add(ITEM)
      end
      global.instance_variable_set(A::STORE,prior.merge(STATE=>target).freeze)
      target
    ensure
      @running=false
    end
  end

  def self.study_ready?(global,bag)
    M.center_access?(global) && phase(global)==:briefed && bag && bag.has?(ITEM)
  end

  def self.caretaker(id,event)
    if defined?(PaldeaKitakamiEnding) && PaldeaKitakamiEnding.state($PokemonGlobal)[:step]==:farewell
      return PaldeaKitakamiEnding.on_actor(id,event,:farewell)
    end
    if defined?(PaldeaKitakamiFinalSign) && PaldeaKitakamiFinalSign.phase($PokemonGlobal)==:photo
      return PaldeaKitakamiFinalSign.story(id,event,:rest)
    end
    map,character=$game_map,$game_player
    result=progress(global:$PokemonGlobal,map:map,event:event,id:id,character:character,healer:$player,
      bag:$bag,still_here:-> { $game_map.equal?(map) && $game_player.equal?(character) &&
        !$game_temp.in_battle && !$game_temp.player_transferring },item_available:method(:register_item),
      present:->(step) {
        case step
        when :checked_in
          pbMessage(WELCOME)
          pbMessage("Responsável: Fique no Centro esta noite. Amanhã começa o trabalho de campo.")
          true
        when :rested
          pbConfirmMessage(REST)
        when :briefed
          true
        end
      })
    case result
    when :rested
      pbMessage("De manhã, sua equipe está recuperada. Fale com o responsável para começar a excursão.")
    when :briefed
      pbMessage("Você recebeu o Roto-Stick!")
      pbMessage("Responsável: A atividade é registrar as três placas da história de Kitakami em fotos.")
    when :bag_unavailable
      pbMessage("Não foi possível guardar o Roto-Stick. Fale comigo de novo depois.")
    when :complete
      pbMessage("Responsável: Use o Roto-Stick nas placas. Briar pode ajudar se quiser voltar a Paldea.")
    end
    result
  end

  def self.confirm_transfer(which,global:,map:,event:,id:,player:,bag:,choose:,still_here:)
    where={home: :briefing,road: :invitation}[which]
    return false unless where && V.place?(where,map,event,id,player) && still_here.call && study_ready?(global,bag)
    prior=A.current_state(global)
    line=which==:home ? BACK : REVISIT
    choose.call(line)==true && still_here.call && V.place?(where,map,event,id,player) &&
      A.current_state(global)==prior && study_ready?(global,bag)
  end

  def self.transfer?(id,event,which)
    here=$game_map
    confirm_transfer(which,**V.live(id,event),bag:$bag,choose:->(line) { pbConfirmMessage(line) },
      still_here:-> { $game_map.equal?(here) && !$game_temp.in_battle && !$game_temp.player_transferring })
  end

  def self.school_trip?(id,event)
    if V.phase($PokemonGlobal)==:sent_to_mossui
      return transfer?(id,event,:road)
    end
    V.choose_trip?(id,event)
  end

  def self.road_return?(id,event)
    return transfer?(id,event,:home) if study_ready?($PokemonGlobal,$bag)
    V.on_briefing(id,event)
    false
  end
end

PaldeaMossuiStudy.register_item if defined?(GameData::Item)

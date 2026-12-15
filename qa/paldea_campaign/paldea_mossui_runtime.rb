# Battle/runtime adapter: only the approved Mossui events may invoke it.
module PaldeaMossuiRuntime
  M=PaldeaMossuiOpening
  V=M::V
  F=M::F
  TYPE=:PALDEA_QA_CARMINE
  IDENTITY="PaldeaMossuiCarmineQA".freeze
  DOORS={
    enter:[[15,16],"Paldea: Mossui Community Center entrance [QA]"],
    leave:[[46,17],"Paldea: Mossui Community Center exit [QA]"],
    caretaker:[[44,10],"Paldea: Mossui Community Center caretaker [QA]"],
  }.freeze

  def self.battle(_profile,roster,version:0,prompt:nil)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    type=GameData::TrainerType.try_get(TYPE)
    if type
      return nil unless type.flags.include?(IDENTITY)
    else
      return nil unless pbResolveBitmap("Graphics/Trainers/#{TYPE}") &&
                         pbResolveBitmap("Graphics/Characters/trainer_#{TYPE}")
      GameData::TrainerType.register({id:TYPE,real_name:"Treinadora Pokémon",gender:1,
                                     base_money:56,skill_level:50,flags:[IDENTITY]})
    end
    party=roster.map do |species,level,ability,moves,item|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |move| GameData::Move.exists?(move) } && (!item || GameData::Item.exists?(item))
      mon={species:species,level:level,moves:moves.dup,no_tera:true}
      mon[:gender]=1 unless [:POLTCHAGEIST,:SINISTCHA].include?(species)
      mon[:item]=item if item
      mon
    end
    handler=GameData::Trainer.new({id:[TYPE,"Carmine",version],trainer_type:TYPE,real_name:"Carmine",
                                  version:version,items:[],pokemon:party}).to_trainer
    return nil unless handler.party.length==roster.length
    handler.party.zip(roster).each do |mon,(_,_,ability,_,item)|
      mon.ability=ability
      return nil unless mon.ability_id==ability && (!item || mon.item_id==item)
    end
    pbMessage(prompt || "Carmine: Então vocês são da Academia de Paldea? Quero ver como você batalha.")
    begin
      %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      TrainerBattle.start_core(handler)
    ensure
      $game_temp.clear_battle_rules
    end
  end

  def self.on_carmine(id,event)
    before=M::A.current_state($PokemonGlobal)
    money_before=$player.money
    result=M.challenge(**V.live(id,event),battle:method(:battle))
    return result unless result.is_a?(Array)
    verdict,reward=result
    begin
      $player.money=money_before+reward
    rescue StandardError
      $PokemonGlobal.instance_variable_set(M::A::STORE,before)
      raise
    end
    if verdict==:lost && $player.party.none? { |p| p.able? }
      $player.heal_party
    end
    pbMessage("Kieran: O Centro Comunitário fica logo ali. Podemos avisar o responsável pela viagem.")
    result
  end

  def self.door?(id,event,which)
    stance,label=DOORS.fetch(which)
    return false unless $game_map&.map_id==M::MAP && F.owner?($game_map,event,id,label) &&
                        [$game_player.x,$game_player.y]==stance && M.center_access?($PokemonGlobal)
    true
  end

  def self.on_kieran(id,event)
    return unless M.eligible?($PokemonGlobal) && $game_map&.map_id==M::MAP &&
                  F.owner?($game_map,event,id,"Paldea: Kieran at the Mossui Community Center [QA]")
    if M.center_access?($PokemonGlobal)
      pbMessage("Kieran: O responsável pela viagem está no Centro Comunitário.")
    else
      pbMessage("Kieran: A Carmine quer falar com você.")
    end
  end

  def self.on_caretaker(id,event)
    return unless door?(id,event,:caretaker)
    pbMessage("Responsável: Bem-vindos a Mossui! Obrigado por avisar sobre o grupo da Briar.")
  end
end

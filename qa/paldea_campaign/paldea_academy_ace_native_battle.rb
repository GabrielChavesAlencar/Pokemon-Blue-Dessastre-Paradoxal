# Battle relay for exact future signed PBS trainers. Inert without the manifest.
module PaldeaAcademyAceNativeBattle
  A=PaldeaAcademyAceTournament
  MARK="PaldeaAcademyAceQA".freeze

  def self.audio(cue,win=false)
    return nil unless cue.is_a?(String) && cue.match?(/\A[A-Za-z0-9 _!'().,-]{1,180}\z/) &&
      FileTest.audio_exist?("Audio/BGM/#{cue}")
    pbResolveAudioFile(win ? "../../Audio/BGM/#{cue}" : cue)
  end

  def self.fingerprint(trainer)
    trainer.party.map { |mon| [mon.species,mon.form,mon.level,mon.gender,mon.ability_id,
      mon.moves.map(&:id),mon.item_id,mon.tera_type,mon.shiny?] }
  end

  def self.verified_trainer(kind,ctx)
    return nil unless A.at?(kind,ctx) && defined?(BLUE_PALDEA_ACADEMY_ACE_NATIVE)
    row=BLUE_PALDEA_ACADEMY_ACE_NATIVE[kind]
    return nil unless row.is_a?(Hash) && row.keys.sort==[:battle,:name,:party,:trainer_type,:version,:victory] &&
      row[:trainer_type].to_s.match?(/\APALDEA_ACE_QA_[A-Z_]+\z/) &&
      row[:name].is_a?(String) && !row[:name].empty? && row[:version].is_a?(Integer) && row[:version]>=0 &&
      row[:party].is_a?(Array) && row[:party].length.between?(1,6)
    type=GameData::TrainerType.try_get(row[:trainer_type])
    return nil unless type && type.flags.include?(MARK) && pbResolveBitmap("Graphics/Trainers/#{type.id}") &&
      pbResolveBitmap("Graphics/Characters/trainer_#{type.id}")
    tr=pbLoadTrainer(type.id,row[:name],row[:version])
    return nil unless tr && tr.trainer_type==type.id && tr.name==row[:name] && fingerprint(tr)==row[:party]
    battle,victory=audio(row[:battle]),audio(row[:victory],true)
    battle && victory ? [tr,battle,victory] : nil
  end

  def self.run(kind,ctx)
    return nil unless A.at?(kind,ctx) && A.unlocked?(ctx[:global]) && defined?(BLUE_PALDEA_ACADEMY_ACE_NATIVE) &&
      !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty?
    built=verified_trainer(kind,ctx)
    return nil unless built
    trainer,battle,victory=built
    old=[$PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM]
    begin
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=battle,victory
      setBattleRule(kind==:ryme ? "double" : "single")
      %w[canLose cannotRun noPartner noMoney].each { |v| setBattleRule(v) }
      setBattleRule("outcomeVar",0)
      TrainerBattle.start_core(trainer)
    ensure
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=old
      $game_temp.clear_battle_rules
    end
  end
end

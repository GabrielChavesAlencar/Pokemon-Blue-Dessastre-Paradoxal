# frozen_string_literal: true
# Candidate only; no load/bind side effects. Ten explicitly authored non-leader duels.
module PaldeaGymAssistantNativeBalanceQA
  WRAPPER="Data/blue-paldea-integrated-qa/Gym.rb"
  PINS={
    WRAPPER=>"fd0749908a96b15a8f5d855e04133c51d19f24c67f5a9a01acc4a9014ef797f2",
    "Data/blue-paldea-integrated-qa/Campaign.rb"=>"707d5f0e4e7793e987e757fa26764e0534e8c144f54c4c7c9c0122786a5c09cb",
    "Data/QA02Scripts.rxdata"=>"5fa62c6b33719c949201483dfda3ca7f55baa34cd6866213f2466b4d518bfb80",
    "Data/PluginScripts.rxdata"=>"f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d"
  }.freeze
  ROWS=[
    [8005,:PALDEA_QA_IONO_FAN,"Marti",324,[[:LUXIO,22,0]]],
    [8005,:PALDEA_QA_IONO_FAN,"Michael",324,[[:TYNAMO,22,0],[:FLAAFFY,22,0]]],
    [8009,:PALDEA_QA_MEDALI_STUDENT,"Santiago",64,[[:DUNSPARCE,34,0]]],
    [8009,:PALDEA_QA_MEDALI_SCHOOLGIRL,"Gisela",64,[[:URSARING,34,0]]],
    [8009,:PALDEA_QA_MEDALI_SCHOOLGIRL,"Adara",64,[[:GUMSHOOS,34,0],[:GREEDENT,34,0]]],
    [8010,:PALDEA_QA_ALFORNADA_TRAINER,"Emily",64,[[:GOTHORITA,43,1],[:KIRLIA,43,1]]],
    [8010,:PALDEA_QA_ALFORNADA_TRAINER,"Rafael",64,[[:GRUMPIG,43,0],[:INDEEDEE,43,1],[:MEDICHAM,43,0]]],
    [8011,:PALDEA_QA_MONTENEVERA_TAS,"Tas",64,[[:SHUPPET,40,0],[:GREAVARD,40,1]]],
    [8011,:PALDEA_QA_MONTENEVERA_LANI,"Lani",64,[[:HAUNTER,40,1],[:MISDREAVUS,40,1]]],
    [8011,:PALDEA_QA_MONTENEVERA_MC_SLEDGE,"MC Sledge",64,[[:SABLEYE,40,0],[:DRIFBLIM,40,0]]]
  ].map{|r|r[4].each(&:freeze).freeze;r.freeze}.freeze
  def self.note(s);Paldea02.note(s);rescue StandardError;nil;end
  def self.owned?
    @ready && defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
       Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.source?(loc)
    loc && (loc==WRAPPER || File.expand_path(loc)==File.expand_path(WRAPPER))
  end
  def self.row(trainer)
    return unless owned? && trainer.is_a?(NPCTrainer) && $game_map && $game_temp
    return unless PaldeaIntegrated.approved?($game_map.map_id)
    ROWS.find{|r|r[0,3]==[$game_map.map_id,trainer.trainer_type,trainer.name]}
  rescue StandardError,ScriptError
    nil
  end
  def self.signature(p)
    [p.species,p.form,p.gender,p.moves.map(&:id),p.item_id,p.ability_id,p.tera_type,p.nature,p.iv.dup,p.ev.dup]
  end
  def self.scope?(row,locations)
    !$game_temp.player_transferring &&
      !PaldeaAndroidGymDuel.scope &&
      locations.any?{|loc| source?(loc.path) && loc.lineno==row[3]} &&
      $game_temp.battle_rules["moneyGain"]==false
  end
  def self.prepare(trainer,row)
    return unless $player && BlueCampaign.active?
    return unless trainer.party.is_a?(Array) && trainer.party.length==row[4].length
    return unless trainer.party.zip(row[4]).all?{|p,r|p && !p.egg? &&
      !$player.party.any?{|m|m.equal?(p)} && [p.species,p.level,p.gender]==r &&
      p.item_id.nil?}
    level=BlueCampaign.trainer_level(trainer,$player.party)
    return unless level.is_a?(Integer) && level.between?(1,GameData::GrowthRate.max_level)
    copies=trainer.party.map do |p|
      copy=Marshal.load(Marshal.dump(p));sig=signature(p)
      copy.level=level;copy.calc_stats;copy.heal
      return unless signature(copy)==sig && copy.level==level && copy.hp==copy.totalhp &&
        copy.status==:NONE && copy.moves.all?{|m|m.pp==m.total_pp}
      copy
    end
    [level,copies]
  rescue StandardError,ScriptError=>e
    note("PALDEA_GYM_ASSISTANT_BALANCE_ERROR #{e.class}");nil
  end
  module Play
    def play(trainer,*args,**kw,&block)
      m=PaldeaGymAssistantNativeBalanceQA
      row=m.row(trainer)
      return super unless row && m.scope?(row,caller_locations(1,32))
      prepared=m.prepare(trainer,row)
      unless prepared
        m.note("PALDEA_GYM_ASSISTANT_BALANCE_REFUSED map=#{row[0]} name=#{row[2]}")
        return nil
      end
      level,party=prepared;original=trainer.party
      begin
        trainer.party=party
        m.note("PALDEA_GYM_ASSISTANT_BALANCE_READY map=#{row[0]} name=#{row[2]} level=#{level}")
        super
      ensure
        trainer.party=original
      end
    end
  end
  # Previous R110 bind already verified the exact original Gym.rb source.
  # Do not traverse Method#super_method again through the newly-prepended
  # chain. Use the exact immediate owner plus prior attestation and pins.
  def self.bind!(crypto)
    step="bootstrap"
    return false unless defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      defined?(PaldeaAndroidGymDuel) && defined?(PaldeaAndroidDisposableProfile) && defined?(BlueCampaign)
    return true if @ready && PaldeaAndroidGymDuel.singleton_class.ancestors.include?(Play)
    @ready=false
    step="prior_r110_ready"
    raise "R110 predecessor not bound" unless defined?(PaldeaL5NativeTrainerBalanceQA) &&
      PaldeaL5NativeTrainerBalanceQA.instance_variable_get(:@ready)==true
    predecessor=PaldeaL5NativeTrainerBalanceQA::Play
    step="prior_r110_ancestry"
    raise "R110 predecessor not first" unless PaldeaAndroidGymDuel.singleton_class.ancestors.first.equal?(predecessor)
    step="prior_r110_method_owner"
    method=PaldeaAndroidGymDuel.method(:play)
    raise "play owner not exact R110 predecessor" unless method.owner.equal?(predecessor)
    step="pin_R110_module"
    PaldeaAndroidDisposableProfile.verify!("Data/blue-paldea-integrated-qa/PaldeaL5NativeTrainerBalanceQA.rb",
      "6e4544c69868b29e55e219809ddb704d6e12093e7038f4ac466c5a88185115e2",crypto,32000)
    PINS.each do |p,h|
      step="pin:"+p
      PaldeaAndroidDisposableProfile.verify!(p,h,crypto,80_000_000)
    end
    step="prepend"
    PaldeaAndroidGymDuel.singleton_class.prepend(Play)
    step="confirm_prepend"
    chain=PaldeaAndroidGymDuel.singleton_class.ancestors
    raise "assistant predecessor order" unless chain.first.equal?(Play) &&
      chain.index(predecessor) && chain.index(predecessor)>chain.index(Play)
    @ready=true
    note("PALDEA_GYM_ASSISTANT_BALANCE_BOUND")
    true
  rescue StandardError,ScriptError=>e
    @ready=false
    detail=e.message.to_s.gsub(/[\r\n]+/," ")[0,160]
    note("PALDEA_GYM_ASSISTANT_BALANCE_BIND_REFUSED step=#{step} error=#{e.class} detail=#{detail}")
    false
  end
end

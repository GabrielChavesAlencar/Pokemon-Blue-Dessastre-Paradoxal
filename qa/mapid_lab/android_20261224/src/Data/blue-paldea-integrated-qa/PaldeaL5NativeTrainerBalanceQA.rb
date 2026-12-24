# frozen_string_literal: true
# INACTIVE. Only R110's validated ordinary trainer scope; never global campaign.
module PaldeaL5NativeTrainerBalanceQA
  WRAPPER="Data/blue-paldea-integrated-qa/Gym.rb"
  PINS={
    "Data/blue-paldea-integrated-qa/Campaign.rb"=>"707d5f0e4e7793e987e757fa26764e0534e8c144f54c4c7c9c0122786a5c09cb",
    WRAPPER=>"fd0749908a96b15a8f5d855e04133c51d19f24c67f5a9a01acc4a9014ef797f2",
    "Data/QA02Scripts.rxdata"=>"5fa62c6b33719c949201483dfda3ca7f55baa34cd6866213f2466b4d518bfb80",
    "Data/PluginScripts.rxdata"=>"f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d",
    "Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR110LoteAtestadoQA.rb"=>"fb1a99778072e4b638d4abb6b907126449f430babb6fcad5ec285311e464df30"
  }.freeze
  def self.note(s)
    Paldea02.note(s)
  rescue StandardError
    nil
  end
  def self.owned?
    @ready && defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      defined?(PaldeaRouteTrainerR18QA) && PaldeaRouteTrainerR18QA.clone?
  end
  def self.scoped?(trainer)
    owned? && trainer.is_a?(NPCTrainer) &&
      PaldeaRouteTrainerR18QA.guard?(trainer.trainer_type)
  rescue StandardError,ScriptError
    false
  end
  def self.signature(p)
    [p.species,p.form,p.gender,p.moves.map(&:id),p.item_id,p.ability_id,p.tera_type,p.nature,p.iv.dup,p.ev.dup]
  end
  def self.exact_row(trainer)
    map=$game_map;player=$game_player
    return nil unless map && player && $player && $game_temp
    return nil unless trainer.party.is_a?(Array) && trainer.party.size.between?(1,6)
    return nil if trainer.party.any?{|p|!p || p.egg? || $player.party.any?{|member|member.equal?(p)}}
    matches=PaldeaRouteTrainerR18QA::ROWS.fetch(map.map_id,[]).select do |row|
      eid,source,title,type,_,x,y,sx,sy,_,roster=row
      next false unless type==trainer.trainer_type && roster.length==trainer.party.length
      event=map.events[eid]
      next false unless event && [event.x,event.y]==[x,y] &&
        [PaldeaRouteTrainerR18QA.name(row),PaldeaRouteTrainerR18QA.legacy_name(row)].include?(event.name) &&
        (player.x-x).abs+(player.y-y).abs==1
      roster.zip(trainer.party).all? do |authored,p|
        species,form,level,gender,moves,held=authored
        sig=signature(p)
        sex=(p.gender==gender || (PaldeaRouteTrainerR18QA.native_random_gender?(row,species,form,level,gender) && [0,1].include?(p.gender)))
        sex && sig.values_at(0,1,3,4)==[species,form,moves,held] && p.level==level
      end
    end
    matches.length==1 ? matches.first : nil
  end
  def self.prepare(trainer)
    return nil unless defined?(BlueCampaign) && BlueCampaign.active? && BlueCampaign.respond_to?(:trainer_level)
    row=exact_row(trainer);return nil unless row
    level=BlueCampaign.trainer_level(trainer,$player.party)
    return nil unless level.is_a?(Integer) && level.between?(1,GameData::GrowthRate.max_level)
    copies=trainer.party.map do |p|
      mon=Marshal.load(Marshal.dump(p))
      sig=signature(p)
      mon.level=level
      mon.calc_stats
      mon.heal
      return nil unless signature(mon)==sig && mon.level==level && mon.hp==mon.totalhp &&
        mon.status==:NONE && mon.moves.all?{|mv|mv.pp==mv.total_pp}
      mon
    end
    [row,level,copies]
  rescue StandardError,ScriptError=>e
    note("L5_BALANCE_PREPARE_ERROR #{e.class}")
    nil
  end
  module Play
    def play(trainer,*args,**kw,&block)
      return super unless PaldeaL5NativeTrainerBalanceQA.scoped?(trainer)
      prepared=PaldeaL5NativeTrainerBalanceQA.prepare(trainer)
      unless prepared
        PaldeaL5NativeTrainerBalanceQA.note("L5_BALANCE_REFUSED map=#{$game_map.map_id}")
        return false
      end
      row,level,party=prepared
      original=trainer.party
      begin
        trainer.party=party
        PaldeaL5NativeTrainerBalanceQA.note("L5_BALANCE_READY map=#{$game_map.map_id} event=#{row[0]} level=#{level} count=#{party.length}")
        super
      ensure
        trainer.party=original
      end
    end
  end
  # Exact original Gym.rb verified: its play captures roster before entering
  # Creation, which suppresses BlueCampaign. We scale before that capture.
  def self.bind!(crypto)
    return false unless defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      defined?(PaldeaAndroidGymDuel) && defined?(PaldeaRouteTrainerR18QA) &&
      defined?(PaldeaAndroidDisposableProfile) && defined?(BlueCampaign) && defined?(NPCTrainer)
    return true if @ready && PaldeaAndroidGymDuel.singleton_class.ancestors.include?(Play)
    return false unless PaldeaAndroidGymDuel.respond_to?(:play)
    # Campaign.rb prepends League#play; original implementation remains in super chain.
    method=PaldeaAndroidGymDuel.method(:play)
    original=false
    while method
      loc=method.source_location
      original ||= !!(loc && (loc[0]==WRAPPER || File.expand_path(loc[0])==File.expand_path(WRAPPER)))
      method=method.super_method
    end
    return false unless original
    PINS.each{|p,h|PaldeaAndroidDisposableProfile.verify!(p,h,crypto,80_000_000)}
    PaldeaAndroidGymDuel.singleton_class.prepend(Play)
    @ready=true
    note("L5_BALANCE_NATIVE_BOUND")
    true
  rescue StandardError,ScriptError=>e
    @ready=false;note("L5_BALANCE_BIND_REFUSED #{e.class}");false
  end
end

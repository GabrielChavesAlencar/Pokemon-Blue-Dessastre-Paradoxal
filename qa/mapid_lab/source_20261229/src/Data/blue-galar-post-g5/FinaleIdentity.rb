# Exact authored Galar Finale event identities. Does not modify generic trainer
# evolution, ordinary wild encounters, player party, or signed V3 catalog.
module MapIDGalarFinaleIdentity
  extend self
  TAG=:@mapid_galar_finale_team_key
  SIG=:@mapid_galar_finale_team_signature
  MEM=:@mapid_galar_finale_member_signature
  def ready?;@ready==true;end
  def context?
    defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted? && $game_map &&
      defined?(MapIDGalarDynamax) && MapIDGalarDynamax.region?
  end
  def scope
    return nil unless context?
    s=MapIDGalarFinale::NativeTrainerRunner.scope
    s if s.is_a?(Hash) && s[:map]==$game_map.map_id && s[:token]
  end
  def owns?(trainer)
    s=scope
    key=trainer && trainer.instance_variable_get(TAG)
    return false unless s && key && trainer.instance_variable_get(SIG).is_a?(Array)
    Array(s[:opponents]).any?{|t|t.instance_variable_get(TAG)==key && t.name==trainer.name && t.trainer_type==trainer.trainer_type}
  end
  def owns_all?(trainers)
    ts=Array(trainers);!ts.empty? && ts.all?{|t|owns?(t)}
  end
  def item_id(pk)
    i=pk.respond_to?(:item_id) ? pk.item_id : pk.item
    i=i.id if i.respond_to?(:id);i==:NONE ? nil : i
  end
  def ability_id(pk)
    a=pk.respond_to?(:ability_id) ? pk.ability_id : pk.ability
    a=a.id if a.respond_to?(:id);a
  end
  def sig(pk)
    [pk.species_data.id.to_sym,pk.species.to_sym,pk.form_simple,pk.species_data.types.map(&:to_sym),pk.level,
      pk.moves.map{|m|m.id.to_sym},item_id(pk),ability_id(pk),!!pk.gmax_factor]
  end
  def authored_signature(pk,spec,id,level)
    sd=GameData::Species.get(id)
    expected=[sd.id.to_sym,sd.species.to_sym,sd.form,sd.types.map(&:to_sym),level,
      spec.fetch("moves").map(&:to_sym),spec["item"] ? spec["item"].to_sym : nil,
      spec["ability"] ? spec["ability"].to_sym : ability_id(pk),spec["gmax"]==true]
    actual=sig(pk)
    raise "Finale authored roster mismatch #{id}: #{actual.inspect} expected #{expected.inspect}" unless actual==expected
    expected.freeze
  end
  module FoeTag
    def foe(key)
      t=super
      row=@rows.fetch(key);spec=row[:catalog].fetch("team")
      raise "Finale authored roster count #{key}" unless t.party.size==spec.size
      level=BlueCampaign.wild_level($player.party)
      signature=t.party.zip(spec).map do |pk,sp|
        s=MapIDGalarFinaleIdentity.authored_signature(pk,sp,species_id(sp),level)
        pk.instance_variable_set(MEM,s);s
      end.freeze
      t.instance_variable_set(TAG,key.to_s);t.instance_variable_set(SIG,signature)
      t
    end
    def identity_probe_all!
      @rows.keys.sort.to_h{|k|t=foe(k);[k,t.party.size]}
    end
  end
  module ScopedCampaign
    def boss?(trainer);return true if MapIDGalarFinaleIdentity.owns?(trainer);super;end
    def trainer_level(trainer,party=$player.party);return wild_level(party) if MapIDGalarFinaleIdentity.owns?(trainer);super;end
    def expand_master_teams(trainers,level);return trainers if MapIDGalarFinaleIdentity.owns_all?(trainers);super;end
  end
  module ScopedStory
    def regional_first_boss?(trainers);return true if MapIDGalarFinaleIdentity.owns_all?(trainers);super;end
  end
  module ScopedMoves
    def apply(battle)
      return true if MapIDGalarFinaleIdentity.owns_all?(battle.instance_variable_get(:@opponent))
      super
    end
  end
  def wild_scope
    return nil unless context?
    w=MapIDGalarFinale::NativeWildRunner.scope;r=MapIDGalarFinale::NativeMaxRaidRunner.scope
    return nil if w && r
    s=w || r
    s if s.is_a?(Hash) && s[:map]==$game_map.map_id && s[:token] && s[:pid] && s[:level]
  end
  def wild_exact?(args)
    s=wild_scope;return false unless s && Array(args[4]).empty?
    ps=Array(args[2]);p=ps.first
    ps.length==1 && p.is_a?(Pokemon) && p.personalID==s[:pid] &&
      p.species.to_s==s[:species] && p.form_simple==s[:form] && p.form==s[:form] && p.level==s[:level]
  end
  module ExactWildTeams
    def initialize(*args,**kw,&block)
      return super unless MapIDGalarFinaleIdentity.wild_exact?(args)
      # We are directly before BlueJourney::WildTeams. Invoke only its next
      # method, skipping the one global level/moves reset for this exact
      # authenticated scripted boss. Every other ancestor still executes.
      method0=method(:initialize)
      method0=method0.super_method while method0 && method0.owner!=BlueJourney::WildTeams
      next_method=method0 && method0.super_method
      raise "Finale protected wild chain unavailable" unless next_method
      MapIDGalarFinaleIdentity.log("EXACT WILD BYPASS #{args[2].first.species} level=#{args[2].first.level}")
      next_method.call(*args,**kw,&block)
    end
  end
  def log(msg)
    if defined?(GalarFinaleNativeQA) && GalarFinaleNativeQA.active?
      GalarFinaleNativeQA.log(msg)
    elsif defined?(Paldea02) && Paldea02.respond_to?(:note)
      Paldea02.note(msg)
    end
  end
  module NativeWitness
    def pbStartBattle(*args,&block)
      m=MapIDGalarFinaleIdentity
      if (s=m.scope)
        foes=Array(@opponent)
        raise "Finale native trainer ownership/count mismatch" unless foes.length==s[:opponents].length && m.owns_all?(foes)
        expected=s[:opponents].map{|t|t.instance_variable_get(SIG)}
        actual=foes.map{|t|t.party.map{|pk|m.sig(pk)}}
        raise "Finale final native authored party mismatch #{s[:names].inspect}: #{actual.inspect} expected #{expected.inspect}" unless actual==expected
        engine=Array(@party2).compact.map{|pk|m.sig(pk)}
        raise "Finale engine enemy identity mismatch" unless engine==expected.flatten(1)
        if s[:expected_sides]==[2,2]
          party=$PokemonGlobal.partner && $PokemonGlobal.partner[3]
          raise "Finale native partner missing" unless party.is_a?(Array) && !party.empty?
          ps=party.map{|pk|pk.instance_variable_get(MEM)}
          raise "Finale native partner roster mismatch" unless ps.all? && party.map{|pk|m.sig(pk)}==ps
          actual_partner=Array(@party1).compact.last(ps.length).map{|pk|m.sig(pk)}
          raise "Finale engine partner identity mismatch" unless actual_partner==ps
        end
        m.log("FINAL NATIVE EXACT ROSTER #{foes.map{|t|t.instance_variable_get(TAG)}.inspect} #{actual.inspect}")
      elsif (s=m.wild_scope)
        p=Array(@party2).first
        m.log("FINAL NATIVE WILD IDENTITY expected #{[s[:species],s[:form],s[:level],s[:pid]].inspect} actual #{p && [p.species.to_s,p.form,p.level,p.personalID,p.moves.map(&:id)].inspect}")
        # Native V3 witnesses still reject any incorrect identity or battle shape.
      end
      super
    end
  end
  def bind!(runner)
    return true if ready?
    raise "Finale identity dependencies" unless runner.is_a?(MapIDGalarFinale::NativeTrainerRunner) &&
      defined?(BlueJourney::WildTeams) && defined?(BlueCampaign) && defined?(BlueTrainerMoves) &&
      Battle.ancestors.include?(BlueJourney::WildTeams)
    source_pins={"Journey.rb"=>"f0a8ee32f9dbcbc52db5c062d9e2ece74606ff7ab4a35198a4a8ddd38994667e","Campaign.rb"=>"5de533cb55bc446a6bd34b50f83afb845c4d43c64ecbca830e3bb81612db28e5","Story.rb"=>"6c176bd3e64ce081a8ea31f9a14f87f28ec0bd2b2513407af31d3938b6ae3168","Balance.rb"=>"589aaf6e79345da90588a79adf433915d5893ce53e9101b2e7ac51905d55dd69"}
    source_pins.each do |file,hash|
      path=File.join("Plugins","ZZZZ Blue Story and Presentation",file)
      raise "Finale adaptation source changed #{file}" unless File.file?(path) && Digest::SHA256.file(path).hexdigest==hash
    end
    MapIDGalarFinale::NativeTrainerRunner.prepend(FoeTag) unless MapIDGalarFinale::NativeTrainerRunner.ancestors.include?(FoeTag)
    BlueCampaign.singleton_class.prepend(ScopedCampaign) unless BlueCampaign.singleton_class.ancestors.include?(ScopedCampaign)
    BlueStory.singleton_class.prepend(ScopedStory) unless BlueStory.singleton_class.ancestors.include?(ScopedStory)
    BlueTrainerMoves.singleton_class.prepend(ScopedMoves) unless BlueTrainerMoves.singleton_class.ancestors.include?(ScopedMoves)
    BlueJourney::WildTeams.prepend(ExactWildTeams) unless BlueJourney::WildTeams.ancestors.include?(ExactWildTeams)
    chain=Battle.ancestors
    raise "Finale wild bypass adjacency not proven" unless chain.index(ExactWildTeams) && chain.index(ExactWildTeams)+1==chain.index(BlueJourney::WildTeams)
    Battle.prepend(NativeWitness) unless Battle.ancestors.include?(NativeWitness)
    @runner=runner;@ready=true
  end
  def probe_all!
    raise "Finale roster identity not bound" unless ready? && @runner
    rows=@runner.identity_probe_all!
    raise "Finale catalog inventory changed" unless rows.size==45 && rows.values.sum==179
    log("FINAL NATIVE CATALOG EXACT #{rows.size} teams #{rows.values.sum} members")
    rows
  end
end

# INACTIVE: explicit bind only in the authenticated Paldea clone.
# Scope: existing native coordinate-owned random encounters, not static foes.
module PaldeaAuthoredWildIdentityQA
  IDS=[8000,8001,8002,8003,8004,8005,8006,8007,8008,8009,8010,8011,8012,8013,8014,8018,8019,8020,8021,8022,8023,8024,8025,8026,8028,8034,8038,8040,8092,8093,8101,8112].freeze
  PINS={
    "Data/QA02Scripts.rxdata"=>"5fa62c6b33719c949201483dfda3ca7f55baa34cd6866213f2466b4d518bfb80",
    "Data/PluginScripts.rxdata"=>"f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d",
    "Data/blue-paldea-opening/PaldeaAndroidWestHabitat.rb"=>"baf2b5b666a47737334c60c5f3de6555581294b449f6e7419da06fc799a1b420",
    "Data/blue-paldea-opening/MapIDPaldeaFieldEncounter.rb"=>"655b565210ec25be10e7ad35ebc502841728c719dccc0cd64d0d6e8a19899755"
  }.freeze
  KEY=:paldea_qa_identity_receipt
  class ContractError < StandardError;end
  def self.ready?; @bound==true;end
  def self.scope
    return nil unless ready? && BlueKalosAndroidBoot.owned? &&
      PaldeaWildNaturalRoutesPilotQA.ready? && PaldeaWildNaturalRoutesPilotQA.has_able_party? &&
      BlueCampaign.active? && MapIDPaldeaFieldEncounter.live? && $game_map && IDS.include?($game_map.map_id)
    context=MapIDPaldeaFieldEncounter.instance_variable_get(:@scope)
    entry=BluePaldeaHabitat.here
    return nil unless context.is_a?(Hash) && entry.is_a?(Array) && entry.size==3 &&
      entry[0]==context[:method] && [:Land,:Cave].include?(entry[0]) &&
      entry[2].is_a?(Array) && !entry[2].empty?
    return nil unless PaldeaWildNaturalRoutesPilotQA.current_entry || BluePaldeaHabitat.dex_maps.include?($game_map.map_id)
    [context,entry]
  rescue StandardError,ScriptError
    nil
  end
  # Native flute/ability effects can change the raw level. Species identity and
  # weight membership must still be exact; the campaign later owns final level.
  def self.matches?(entry,species,level)
    species.is_a?(Symbol) && level.is_a?(Integer) && level.between?(1,GameData::GrowthRate.max_level) &&
      entry[2].any?{|w,id,lo,hi| id==species && w.is_a?(Integer) && w>0 && lo.is_a?(Integer) && hi.is_a?(Integer)}
  end
  def self.receipt(context)
    context[KEY] ||= {selecting:false,rolls:[],starting:false,pending:[],generating:nil,foes:[],proofs:[]}
  end
  def self.exact_pair?(state,pair)
    pair.is_a?(Array) && pair.length==2 && state[:rolls].any?{|r|r[0].equal?(pair) && r[1]==pair}
  end
  def self.note(message)
    Paldea02.note("PALDEA_AUTHORED_WILD_IDENTITY_QA #{message}")
  rescue StandardError,ScriptError
    nil
  end
  def self.signature(mon)
    sig=[mon.species,mon.form,mon.level]
    if [:LECHONK,:OINKOLOGNE].include?(mon.species)
      raise ContractError,"authored gender/form mismatch" unless [0,1].include?(mon.gender) && sig[1]==mon.gender
    end
    sig
  end
  module Selection
    def choose_wild_pokemon(kind,chance_rolls=1)
      active=PaldeaAuthoredWildIdentityQA.scope
      return super unless active && active[1][0]==kind && equal?($PokemonEncounters)
      context,entry=active;state=PaldeaAuthoredWildIdentityQA.receipt(context)
      previous=state[:selecting];state[:selecting]=true
      begin
        pair=super
        now=PaldeaAuthoredWildIdentityQA.scope
        if now && now[0].equal?(context) && pair.is_a?(Array) && pair.size==2 &&
          PaldeaAuthoredWildIdentityQA.matches?(entry,pair[0],pair[1]) &&
          PaldeaAuthoredWildIdentityQA.matches?(now[1],pair[0],pair[1])
          state[:rolls]<<[pair,pair.dup.freeze]
          PaldeaAuthoredWildIdentityQA.note("roll map=#{$game_map.map_id} kind=#{kind} species=#{pair[0]} raw_level=#{pair[1]}")
        else
          PaldeaAuthoredWildIdentityQA.note("rejected unowned roll map=#{$game_map.map_id}")
        end
        pair
      ensure
        state[:selecting]=previous
      end
    end
    def allow_encounter?(pair,repel_active=false)
      active=PaldeaAuthoredWildIdentityQA.scope
      if active && equal?($PokemonEncounters)
        state=PaldeaAuthoredWildIdentityQA.receipt(active[0])
        return false unless PaldeaAuthoredWildIdentityQA.exact_pair?(state,pair)
      end
      super
    end
  end
  module Evolution
    def wild_option(species,base_level,cap,roll=nil)
      active=PaldeaAuthoredWildIdentityQA.scope
      if active && PaldeaAuthoredWildIdentityQA.receipt(active[0])[:selecting] &&
        PaldeaAuthoredWildIdentityQA.matches?(active[1],species,base_level)
        return [species,base_level]
      end
      super
    end
  end
  module BattleEntry
    def start(*args,can_override:false)
      active=PaldeaAuthoredWildIdentityQA.scope
      return super unless can_override && active
      state=PaldeaAuthoredWildIdentityQA.receipt(active[0])
      return super if state[:starting] # nested native override, not the selected random battle
      available=state[:rolls].dup
      selected=[]
      args.each do |a|
        i=available.index{|r|r[0].equal?(a)&&r[1]==a}
        selected<<available.delete_at(i) if i
      end
      unless args.size.between?(1,2) && selected.size==args.size
        PaldeaAuthoredWildIdentityQA.note("rejected unauthenticated encounter map=#{$game_map.map_id}")
        return false
      end
      state[:rolls].replace(available)
      state[:pending]=selected.map{|r|r[1]}
      state[:starting]=true;state[:final_visual]=nil;state[:seasonal]=[]
      begin
        super
      rescue PaldeaAuthoredWildIdentityQA::ContractError=>e
        PaldeaAuthoredWildIdentityQA.note("refused before battle: #{e.message}")
        false
      ensure
        state[:starting]=false;state[:generating]=nil;state[:pending].clear;state[:foes].clear;state[:proofs].clear;state[:final_visual]=nil;state[:seasonal].clear
      end
    end
  end
  module Generation
    def pbGenerateWildPokemon(species,level,isRoamer=false)
      active=PaldeaAuthoredWildIdentityQA.scope
      return super if !active || isRoamer
      state=PaldeaAuthoredWildIdentityQA.receipt(active[0])
      return super unless state[:starting] && !state[:pending].empty?
      expected_pair=state[:pending].shift
      raise ContractError,"native generation pair changed" unless expected_pair==[species,level]
      data=GameData::Species.get(species)
      state[:generating]=data;state[:seasonal_constructor]=nil
      begin
        mon=super
        expected=BlueCampaign.wild_level
        expected_form=data.form
        if data.id==:LECHONK && data.species==:LECHONK && data.form==0 && mon && mon.species==:LECHONK
          # The source row is unsexed base species; the native gender getter
          # supplies the exact engine-specific visual form without an extra roll.
          expected_form=mon.gender
          raise ContractError,"invalid Lechonk gender" unless [0,1].include?(expected_form)
        elsif [:OINKOLOGNE,:OINKOLOGNE_1].include?(data.id) && data.species==:OINKOLOGNE &&
            [0,1].include?(data.form) && mon && mon.species==:OINKOLOGNE
          # Oinkologne forms are distinct source rows and weights. Align the
          # exact drawn form and gender, never remap the draw to the other row.
          if mon.form!=data.form || mon.gender!=data.form
            mon.form_simple=data.form
            # QA02 gender is cached from personalID; reset only this newly
            # generated foe, with the selected compiled form set first.
            mon.instance_variable_set(:@gender,nil)
            mon.gender=data.form unless mon.gender==data.form
            raise ContractError,"compiled Oinkologne gender incompatible" unless mon.gender==data.form
            mon.form=data.form
            mon.reset_moves
            mon.calc_stats
            mon.heal
          end
        end
        raise ContractError,"generated identity/level changed" unless mon &&
          PaldeaAuthoredWildIdentityQA.signature(mon)==[data.species,expected_form,expected]
        state[:foes]<<mon
        state[:proofs]<<PaldeaAuthoredWildIdentityQA.signature(mon).freeze
        PaldeaAuthoredWildIdentityQA.note("generated map=#{$game_map.map_id} species=#{data.id} form=#{expected_form} level=#{mon.level}")
        mon
      ensure
        state[:generating]=nil
      end
    end
    private :pbGenerateWildPokemon
  end
  # Native QA02 getForm uses pbGetSeason for these species, regardless of the
  # exact authored form ID. Suppress that one getter only for the actual newly
  # constructed foe and its authenticated engine clone. Never alter save data,
  # unrelated party Pokemon, the global season or other form callbacks.
  module SeasonalConstructor
    def initialize(species,*args,**kw,&block)
      active=PaldeaAuthoredWildIdentityQA.scope
      if active
        state=PaldeaAuthoredWildIdentityQA.receipt(active[0])
        data=state[:generating]
        if state[:starting] && data && [:DEERLING,:SAWSBUCK].include?(data.species) &&
            [data.id,data.species].include?(GameData::Species.get(species).id)
          raise ContractError,"seasonal duplicate constructor" if state[:seasonal_constructor]
          state[:seasonal_constructor]=self
          state[:seasonal]<<[self,data.form]
        end
      end
      super
    end
  end
  module SeasonalForm
    def call(func,mon,*args)
      active=PaldeaAuthoredWildIdentityQA.scope
      if active && func=="getForm" && [:DEERLING,:SAWSBUCK].include?(mon.species)
        state=PaldeaAuthoredWildIdentityQA.receipt(active[0])
        row=state[:seasonal]&.find{|p,f|p.equal?(mon)}
        return nil if state[:starting] && row && mon.form_simple==row[1]
      end
      super
    end
  end
  module StoryPolicy
    def replacement(source,limit)
      active=PaldeaAuthoredWildIdentityQA.scope
      if active
        selected=PaldeaAuthoredWildIdentityQA.receipt(active[0])[:generating]
        return source if selected && source.id==selected.id
      end
      super
    end
    def adjust(mon,limit)
      active=PaldeaAuthoredWildIdentityQA.scope
      if active
        state=PaldeaAuthoredWildIdentityQA.receipt(active[0])
        if state[:starting] && state[:foes].any?{|p|p.equal?(mon)}
          copy=Marshal.load(Marshal.dump(mon))
          row=state[:seasonal].find{|p,f|p.equal?(mon)}
          state[:seasonal]<<[copy,row[1]] if row
          return copy
        end
      end
      super
    end
  end
  # Visual consumers may inspect the final party, but never mutate the
  # receipt or infer authenticity from a matching species or level alone.
  def self.authenticated_final_battle?(battle)
    active=scope
    return false unless active && battle && battle.respond_to?(:pbParty) && battle.respond_to?(:opponent) &&
      battle.opponent.nil?
    state=active[0][KEY]
    return false unless state.is_a?(Hash) && state[:starting]
    proof=state[:final_visual]
    return false unless proof.is_a?(Array) && proof.size==3 && proof[0].equal?(battle)
    party=battle.pbParty(1)
    party.is_a?(Array) && !party.empty? && party.size==proof[1].size &&
      party.zip(proof[1]).all?{|a,b|a.equal?(b)} && party.map{|mon|signature(mon)}==proof[2]
  rescue StandardError,ScriptError
    false
  end
  # Verify what the actual native battle receives AFTER WildTeams' copy.
  module FinalBattle
    def initialize(*args)
      active=PaldeaAuthoredWildIdentityQA.scope
      state=PaldeaAuthoredWildIdentityQA.receipt(active[0]) if active
      expected=nil
      if state && state[:starting] && (args[4].nil? || Array(args[4]).empty?)
        party=Array(args[2])
        if !party.empty? && party.size==state[:foes].size &&
           party.zip(state[:foes]).all?{|a,b|a.equal?(b)}
          expected=state[:proofs].dup
          raise ContractError,"generated foe changed before battle" unless party.map{|mon|PaldeaAuthoredWildIdentityQA.signature(mon)}==expected
        end
      end
      result=super
      if expected
        final_party=Array(instance_variable_get(:@party2))
        actual=final_party.map{|mon|PaldeaAuthoredWildIdentityQA.signature(mon)}
        raise ContractError,"final battle identity/level changed" unless actual==expected
        state[:final_visual]=[self,final_party.dup.freeze,actual.map(&:freeze).freeze].freeze
        PaldeaAuthoredWildIdentityQA.note("battle map=#{$game_map.map_id} final=#{actual.inspect}")
      end
      result
    end
  end
  def self.bind!(crypto,approved_copy:false)
    return true if ready?
    return false unless approved_copy.equal?(true) && BlueKalosAndroidBoot.owned? &&
      PaldeaWildNaturalRoutesPilotQA.ready? && PaldeaWildNaturalRoutesPilotQA.instance_variable_get(:@zones).keys.sort==IDS &&
      Object.ancestors.include?(MapIDPaldeaFieldEncounter::NativeTrigger) &&
      Object.ancestors.include?(PaldeaWildNaturalRoutesPilotQA::StepBattle) &&
      PokemonEncounters.ancestors.include?(BluePaldeaHabitat::NativeStep) &&
      PokemonEncounters.ancestors.include?(BlueEvolutionScaling::WildEncounters) &&
      PokemonEncounters.ancestors.include?(PaldeaQAWildProvinceAudio::RollWitness) &&
      Object.ancestors.include?(PaldeaQAWildProvinceAudio::BattleAudio) &&
      Object.ancestors.include?(BlueJourney::Wild) && Battle.ancestors.include?(BlueJourney::WildTeams)
    return false unless defined?(MultipleForms) && MultipleForms.respond_to?(:call) && Pokemon.method_defined?(:form_simple)
    PINS.each{|path,pin|PaldeaAndroidDisposableProfile.verify!(path,pin,crypto,16_000_000)}
    pairs=[[PokemonEncounters,Selection],[BlueEvolutionScaling.singleton_class,Evolution],
      [WildBattle.singleton_class,BattleEntry],[Object,Generation],[BlueStory.singleton_class,StoryPolicy],[Battle,FinalBattle],[Pokemon,SeasonalConstructor],[MultipleForms.singleton_class,SeasonalForm]]
    return false unless pairs.none?{|klass,mod|klass.ancestors.include?(mod)}
    pairs.each{|klass,mod|klass.prepend(mod)}
    return false unless pairs.all?{|klass,mod|klass.ancestors.first.equal?(mod)}
    @bound=true
  rescue StandardError,ScriptError=>e
    @bound=false;note("bind refused #{e.class}");false
  end
end

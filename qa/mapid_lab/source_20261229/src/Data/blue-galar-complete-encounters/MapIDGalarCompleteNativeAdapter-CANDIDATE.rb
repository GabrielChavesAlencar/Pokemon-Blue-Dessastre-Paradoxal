# Inactive integration candidate. Explicit install! after verified native geometry.
# Caller owns native terrain, completed story gates, map and real position.
module MapIDGalarCompleteNativeAdapter
  EDITIONS = [:sword, :shield].freeze
  NATIVE_TO_METHOD = {
    :Land=>:hidden_land, :Cave=>:hidden_land, :Water=>:visible_water,
    :OldRod=>:fishing, :GoodRod=>:fishing, :SuperRod=>:fishing
  }.freeze
  class << self
    def install!(context:, owned:, table_resolver:, step_provider:, scaler:, rng: Random.new)
      raise ArgumentError, "already installed" if @installed
      [context, owned, table_resolver, step_provider, scaler].each do |v|
        raise ArgumentError, "callable required" unless v.respond_to?(:call)
      end
      @context, @owned, @table_resolver, @step_provider, @scaler, @rng =
        context, owned, table_resolver, step_provider, scaler, rng
      @allowed = []
      PokemonEncounters.prepend(EncounterHook)
      if defined?(BlueEvolutionScaling) && BlueEvolutionScaling.respond_to?(:wild_option)
        BlueEvolutionScaling.singleton_class.prepend(EvolutionHook)
      end
      if defined?(BlueStory) && BlueStory.respond_to?(:replacement)
        BlueStory.singleton_class.prepend(ReplacementHook)
      end
      Object.prepend(GenerateHook)
      Battle.prepend(BattleHook) if defined?(Battle) && Battle.is_a?(Class)
      @installed = true
    end

    # Contract: context(native_type) returns exact verified live tile and gate
    # hash or nil, e.g. {map: 7019,x:4,y:7,area:104,weather: :snow}.
    # owned(context_or_nil,type) must true for managed location/type ONLY.
    # table_resolver(context, method, edition) returns ONE approved table id,
    # nil if disallowed. Never pool multiple areas/methods or manufacture weather.
    def owned?(type)
      !!@owned.call(@context.call(type), type)
    end
    def context(type); @context.call(type); end
    def method_for(type); NATIVE_TO_METHOD[type]; end
    def party_ready?
      defined?($player) && $player && $player.respond_to?(:party) &&
        $player.party.any? { |pk| !pk.respond_to?(:egg?) || !pk.egg? }
    end
    def eligible(type, explicit_method=nil)
      ctx = context(type)
      method = explicit_method || method_for(type)
      return [] unless ctx && method && party_ready?
      EDITIONS.filter_map do |edition|
        id = @table_resolver.call(ctx, method, edition)
        next if id.nil?
        rows = MapIDGalarCompleteEncounters.lookup(table_id: id, source_area_id: ctx.fetch(:area), map_id: ctx.fetch(:map), width: ctx.fetch(:width), height: ctx.fetch(:height), x: ctx.fetch(:x), y: ctx.fetch(:y), region: ctx.fetch(:region), edition: edition, method: method, condition: ctx.fetch(:weather), gate_ok: ctx.fetch(:gate_ok), gate_receipts: ctx.fetch(:gate_receipts,{}))
        next unless rows.is_a?(Array) && !rows.empty?
        [edition, id, rows]
      end
    end
    def choose_table(options)
      return nil if options.empty?
      options[@rng.rand(options.length)]
    end
    def rows(type); choose_table(eligible(type)); end
    def chance(type, map); @step_provider.call(type, map); end
    def scale; @scaler.call; end
    def selecting?; !!@selecting; end
    def in_selection
      previous=@selecting
      @selecting=true
      yield
    ensure
      @selecting=previous
    end
    def register(data,type)
      return data unless data
      id=data[0].to_sym
      @allowed << [id,context(type) && context(type)[:map]]
      @allowed=@allowed.last(8)
      data
    end
    def reject(data)
      return unless data
      id=data[0].to_sym
      @allowed.reject! {|s,_| s==id}
    end
    def reset; @allowed=[]; @generated=[]; end
    def map_now
      defined?($game_map) && $game_map && $game_map.map_id
    end
    # Exact source identity is normally numeric form equality. ESPURR is the
    # single proven native alias: FormHandlers uses gender for ESPURR even
    # though the registry has no ESPURR_1; get_species_form returns base form0.
    # Retain natural sex; never generalize this exception to other species.
    def native_form_matches?(pokemon,defn)
      return false unless pokemon && defn && pokemon.species==defn.species
      return true if pokemon.form==defn.form && (!pokemon.respond_to?(:form_simple) || pokemon.form_simple==defn.form)
      return false unless defn.id==:ESPURR && defn.species==:ESPURR && defn.form==0 &&
        pokemon.respond_to?(:gender) && pokemon.respond_to?(:form_simple) && pokemon.respond_to?(:species_data) &&
        [0,1].include?(pokemon.gender) && pokemon.form==pokemon.gender && pokemon.form_simple==pokemon.gender
      alias_data=GameData::Species.get_species_form(:ESPURR,1)
      real=pokemon.species_data
      alias_data && alias_data.id==:ESPURR && alias_data.form==0 &&
        real && real.id==:ESPURR && real.species==:ESPURR && real.form==0 &&
        real.types.sort==defn.types.sort && pokemon.types.sort==defn.types.sort
    end
    # GameData::Species form-specific ids may collapse to base during Pokemon.new.
    # Reassert exact identity on *selected* natural Galar wilds, not trainers or gifts.
    def assert_native_identity!(pokemon,id)
      return pokemon unless defined?(GameData::Species) && pokemon
      defn=GameData::Species.get(id)
      expected_species=defn.species
      expected_form=defn.form
      # Indeedee has genuine sex-specific form data (0 male/1 female).
      if [:INDEEDEE,:MEOWSTIC].include?(expected_species) && [0,1].include?(expected_form) &&
         pokemon.respond_to?(:gender) && pokemon.respond_to?(:gender=) && pokemon.gender!=expected_form
        pokemon.gender=expected_form
      end
      raise "Galar wild generation cannot verify species/form" unless pokemon.respond_to?(:species) && pokemon.respond_to?(:form)
      changed=!native_form_matches?(pokemon,defn)
      if changed
        pokemon.species=expected_species if pokemon.species!=expected_species
        if !native_form_matches?(pokemon,defn)
          if pokemon.respond_to?(:form_simple=)
            pokemon.form_simple=expected_form
          else
            pokemon.form=expected_form
          end
        end
        pokemon.reset_moves if pokemon.respond_to?(:reset_moves)
        pokemon.calc_stats if pokemon.respond_to?(:calc_stats)
        pokemon.heal if pokemon.respond_to?(:heal)
      end
      raise "Galar wild form mismatch #{id}" unless native_form_matches?(pokemon,defn)
      if pokemon.respond_to?(:species_data) && pokemon.species_data.respond_to?(:id)
        raise "Galar wild form identity mismatch #{id}" unless pokemon.species_data.id==defn.id
      end
      if [:INDEEDEE,:MEOWSTIC].include?(expected_species) && [0,1].include?(expected_form) && pokemon.respond_to?(:gender)
        raise "Galar wild explicit sex mismatch #{id}" unless pokemon.gender==expected_form
      end
      if defn.respond_to?(:types) && pokemon.respond_to?(:types)
        raise "Galar wild type mismatch #{id}" unless pokemon.types.sort==defn.types.sort
      end
      pokemon
    end
    def generation_scope(species,is_roamer=false)
      previous=@generating
      index=!is_roamer && @allowed.index {|s,m| s==species.to_sym && m==map_now}
      @generating=index ? species.to_sym : nil
      @allowed.delete_at(index) if index
      result=yield
      if @generating && result
        result=assert_native_identity!(result,@generating)
        @generated ||= []
        @generated << [result.object_id, @generating, map_now]
      end
      result
    ensure
      @generating=previous
    end
    def exact_replacement?(source)
      return false unless source && source.respond_to?(:id)
      source.id.to_sym==@generating || (@wild_ids || []).include?(source.id.to_sym)
    end
    def battle_scope(args)
      previous=@wild_ids
      opponent=args[4]
      party=args[2]
      is_wild=opponent.nil? || (opponent.respond_to?(:empty?) && opponent.empty?)
      @wild_ids = if is_wild && party.respond_to?(:map)
        (@generated || []).select{|oid,_s,m| m==map_now && party.any?{|p| p.object_id==oid}}.map{|_oid,s,_m|s}
      else
        []
      end
      yield
    ensure
      @wild_ids=previous
      reset
    end
    # Actors are explicit, approved and different from random/default steps.
    # Caller must prove exact actor event/current area; no automatic tree/ground/flying spawns.
    def pick_actor(type, method, event_gate:)
      return nil unless [:visible_land,:visible_flying,:visible_ground,:berry_tree].include?(method)
      return nil unless event_gate.call(context(type),method)
      selected=choose_table(eligible(type,method))
      return nil unless selected
      rows=selected[2]
      total=rows.map{|r|r[0]}.sum
      roll=@rng.rand(total)
      rows.each do |w,species,_min,_max|
        return register([species,scale],type) if roll<w
        roll-=w
      end
      nil
    end
  end

  module EncounterHook
    def setup(map_ID)
      result=super
      MapIDGalarCompleteNativeAdapter.reset
      NATIVE_TO_METHOD.each_key do |type|
        next unless MapIDGalarCompleteNativeAdapter.owned?(type)
        next unless @step_chances.is_a?(Hash)
        next if @step_chances.key?(type)
        rate=MapIDGalarCompleteNativeAdapter.chance(type,map_ID)
        @step_chances[type]=rate if rate.is_a?(Numeric) && rate>=0
      end
      result
    end
    def has_encounter_type?(type)
      a=MapIDGalarCompleteNativeAdapter
      return super unless a.owned?(type)
      return false unless a.method_for(type)
      !a.eligible(type).empty?
    end
    def choose_wild_pokemon(type,chance_rolls=1)
      a=MapIDGalarCompleteNativeAdapter
      return super unless a.owned?(type)
      selection=a.rows(type)
      return nil unless selection
      had=@encounter_tables.key?(type)
      old=@encounter_tables[type]
      @encounter_tables[type]=selection[2]
      selected=a.in_selection { super(type,chance_rolls) }
      selected=[selected[0],a.scale] if selected
      a.register(selected,type)
    ensure
      if defined?(selection) && selection
        had ? @encounter_tables[type]=old : @encounter_tables.delete(type)
      end
    end
    def allow_encounter?(enc_data,repel_active=false)
      value=super
      MapIDGalarCompleteNativeAdapter.reject(enc_data) unless value
      value
    end
  end
  module EvolutionHook
    def wild_option(species,base_level,cap,roll=nil)
      return [species,base_level] if MapIDGalarCompleteNativeAdapter.selecting?
      super
    end
  end
  module ReplacementHook
    def replacement(source,*args)
      return source if MapIDGalarCompleteNativeAdapter.exact_replacement?(source)
      super
    end
  end
  module GenerateHook
    def pbGenerateWildPokemon(species,level,isRoamer=false)
      MapIDGalarCompleteNativeAdapter.generation_scope(species,isRoamer) { super }
    end
  end
  module BattleHook
    def initialize(*args,&block)
      MapIDGalarCompleteNativeAdapter.battle_scope(args) { super(*args,&block) }
    end
  end
end


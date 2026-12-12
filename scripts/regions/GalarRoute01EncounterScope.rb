# frozen_string_literal: true
# Detached gate for future method-specific natural encounters; loading is inert.
module BlueGalarRoute01EncounterScope
  MAP=7011
  SIZE=[30,26].freeze
  PINS={}.freeze # final Map7011 + native role/composite + producer IDs; intentionally unsigned
  EDITIONS=[:sword,:shield].freeze
  POOLS={
    hidden_grass: {levels:(2..5), weights:{SKWOVET:40,BLIPBUG:30,CATERPIE:15,GRUBBIN:10,HOOTHOOT:5}.freeze}.freeze,
    visible_grass: {levels:(3..6), weights:{SKWOVET:50,ROOKIDEE:30,WOOLOO:15,NICKIT:5}.freeze}.freeze
  }.freeze
  COMPONENTS={
    north_inner:[[19,6],[20,6],[21,6],[22,6],[18,7],[19,7],[20,7],[21,7]],
    north_east:[[23,7],[22,8],[23,8],[24,8],[23,9],[24,9],[25,9],[24,10],[25,10],[26,10],[25,11]],
    south_east:[[24,16],[25,16],[26,16],[23,17],[24,17],[25,17],[22,18],[23,18],[24,18],[22,19]],
    south_inner:[[19,18],[16,19],[17,19],[18,19],[19,19],[20,19],[16,20],[17,20],[18,20],[19,20],[20,20],[16,21],[17,21]]
  }.transform_values{|band| band.map(&:freeze).freeze}.freeze
  TERRAIN_ID=:TallGrass
  TERRAIN_NUMBER=10

  def self.configure!(revision:, manifest:, verify_map:, verify_producer:)
    raise ArgumentError,"uncertified campaign, map, role or method producers" unless PINS[revision]==manifest && manifest
    raise ArgumentError,"attempt to replace encounter binder" if @bound
    @bound=Contract.new(revision,verify_map,verify_producer)
  end
  def self.active; @bound; end

  class Contract
    def initialize(revision,verify_map,verify_producer)
      raise ArgumentError,"invalid immutable attestation callbacks" unless
        revision.is_a?(String) && revision.match?(/\A[0-9a-f]{64}\z/) &&
        verify_map.is_a?(Proc) && verify_producer.is_a?(Proc)
      @revision,@verify_map,@verify_producer=revision.dup.freeze,verify_map,verify_producer
    end

    # Caller is the trusted native method adapter, not an RMXP event script,
    # species-only match or an ordinary Journey map. Its evidence is issued
    # by the actual hidden-step OR visible-symbol authority, never a shared flag.
    # This scopes an already-selected result; no RNG, spawn rate or battle call.
    def with_selected(method:,edition:,species:,level:,evidence:)
      return nil if @live || !block_given? || !POOLS.key?(method) || !EDITIONS.include?(edition) || !evidence
      pool=POOLS.fetch(method)
      return nil unless pool[:weights].key?(species) && level.is_a?(Integer) && pool[:levels].cover?(level)
      ctx=current
      return nil unless ctx && @verify_producer.call(method,edition,species,level,evidence,ctx)==true
      t={ctx:ctx,method:method,edition:edition,species:species,level:level,step: :armed}
      @live=t
      yield
      return nil unless @live.equal?(t) && t[:step]==:initialized
      {schema:1,map:MAP,xy:ctx[:xy],component:ctx[:component],method:method,edition:edition,
       owner_id:ctx[:story][:owner_id],starter_personal_id:ctx[:story][:starter_personal_id],
       species:species,level:level,form:0,generated:true,initialized:true}.freeze
    ensure
      @live=nil if t && @live.equal?(t)
    end

    # The second return from this predicate cannot claim the same capability.
    # It is consumed before original generation callbacks can re-enter Journey.
    def begin_generator(species,level,is_roamer)
      t=@live
      return nil unless t && t[:step]==:armed && !is_roamer && species==t[:species] &&
         level.eql?(t[:level]) && current?(t)
      t[:step]=:generating
      t
    end

    def end_generator(t,pkmn)
      raise "Galar R01 generated candidate changed" unless @live.equal?(t) && t[:step]==:generating &&
        current?(t) && candidate?(t,pkmn)
      t[:foe]=pkmn
      t[:step]=:generated
      pkmn
    end

    def begin_initializer(foes,opponent)
      t=@live
      return nil unless t && t[:step]==:generated && opponent.nil? &&
        foes.is_a?(Array) && foes.length==1 && foes[0].equal?(t[:foe]) && current?(t) && candidate?(t,foes[0])
      t[:step]=:initializing
      t
    end

    def end_initializer(t,battle)
      party=battle.instance_variable_get(:@party2)
      raise "Galar R01 initialized opponent changed" unless @live.equal?(t) && t[:step]==:initializing &&
        current?(t) && party.is_a?(Array) && party.length==1 && party[0].equal?(t[:foe]) && candidate?(t,party[0]) &&
        battle.instance_variable_get(:@opponent).nil?
      t[:step]=:initialized
      true
    end

    private

    def candidate?(t,p)
      p.is_a?(Pokemon) && p.species==t[:species] && p.level.eql?(t[:level]) && p.form.eql?(0)
    end

    def current
      return nil unless $game_map && $game_player && $player && $game_temp && $PokemonGlobal &&
        $game_map.map_id==MAP && [$game_map.width,$game_map.height]==SIZE &&
        @verify_map.call($game_map,@revision)==true &&
        defined?(BlueGalarRoute01PostWealdSourceGate)
      xy=[$game_player.x,$game_player.y].freeze
      band=COMPONENTS.keys.find{|k| COMPONENTS[k].include?(xy)}
      return nil unless band
      tile=$game_map.terrain_tag(*xy)
      return nil unless tile && tile.id==TERRAIN_ID && tile.id_number==TERRAIN_NUMBER &&
        tile.land_wild_encounters==true
      story=BlueGalarRoute01PostWealdSourceGate.weald_after_mom($PokemonGlobal)
      return nil unless story
      {map:$game_map,avatar:$game_player,player:$player,meta:$PokemonGlobal,temp:$game_temp,
       xy:xy,component:band,story:story}.freeze
    end

    def current?(t)
      live=current
      return false unless live
      previous=t[:ctx]
      [:map,:avatar,:player,:meta,:temp].all?{|k| live[k].equal?(previous[k])} &&
        [:xy,:component,:story].all?{|k| live[k]==previous[k]}
    end
  end
  private_constant :Contract
end

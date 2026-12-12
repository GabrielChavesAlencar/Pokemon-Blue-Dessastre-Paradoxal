# G01H: delayed Galar Route 1 optional item events, no auto-mount.
# This module intentionally has NO enabled map revision or live coordinates.
module BlueGalarRoute01Pickups
  MAP_ID = 7011
  SIZE = [30, 26].freeze
  STATE_IVAR = :@blue_galar_route_01_pickups_v1
  WEALD_MILESTONE = "galar.story.initial-weald-return.v1".freeze
  VERSION = 1
  ITEM_SPECS = {
    south_potion: {
      item: :POTION, quantity: 1, event_name: "GALAR_R01_POTION_SOUTH",
      sector: "south dry niche between the two grass patches",
      capture: "https://www.gamerguides.com/assets/media/17/168/015_Potion.jpg"
    }.freeze,
    east_paralyze_heal: {
      item: :PARALYZEHEAL, quantity: 2, event_name: "GALAR_R01_PARALYZE_HEAL_EAST",
      sector: "east / northeast dry grass clearing adjoining the rock wall",
      capture: "https://www.gamerguides.com/assets/media/17/168/016_Paralyze_Heal.jpg"
    }.freeze
  }.freeze
  REFERENCES = [
    "https://bulbapedia.bulbagarden.net/wiki/Appendix:Sword_and_Shield_walkthrough/Section_2",
    "https://www.serebii.net/pokearth/galar/route1.shtml",
    "https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/galar-beginnings/route-1-revisited"
  ].freeze
  # Historical actors are not yet compiled. Blocking the dry road now could strand
  # Going to Leon / returning to Hop. Validate the east bypass in the *same* revision.
  WOOLOO_POLICY = {
    initial_traverse: :unblocked, weald_return: :temporary_detour_proposed,
    live_barrier: false, event_ids: nil, coordinates: nil, release_witness: nil
  }.freeze
  VECTORS = {2 => [0,1].freeze,4 => [-1,0].freeze,6 => [1,0].freeze,8 => [0,-1].freeze}.freeze
  SEALED_CAPS = [[14,25].freeze,[17,0].freeze].freeze
  REVISION_PINS = {}.freeze

  # Trusted future installer must pin the tested Map7011 runtime hash AND authored
  # binding digest. Attestation checks the actual current compiled map and the
  # reviewed static collision/item-event payload; nothing is inferred from size alone.
  def self.configure!(revision:, binding_sha256:, bindings:, attest_scene:, read_weald_receipt:)
    raise ArgumentError, "route pickup bindings have no validated production pin" unless
      REVISION_PINS[revision] && REVISION_PINS[revision] == binding_sha256
    raise ArgumentError, "already configured" if @contract
    contract = Contract.new(revision: revision, bindings: bindings,
      attest_scene: attest_scene, read_weald_receipt: read_weald_receipt)
    raise ArgumentError, "binding contents do not match pin" unless contract.binding_digest == binding_sha256
    @contract = contract
  end

  def self.claim!(key, interpreter)
    return :unmounted unless @contract
    @contract.claim!(key,interpreter)
  end

  def self.picked_up?(key)
    @contract && @contract.picked_up?(key) || false
  end

  class Contract
    def initialize(revision:,bindings:,attest_scene:,read_weald_receipt:)
      raise ArgumentError, "bad revision pin" unless revision.is_a?(String) && revision.match?(/\A[0-9a-f]{64}\z/)
      raise ArgumentError, "missing trusted integration" unless attest_scene.is_a?(Proc) && read_weald_receipt.is_a?(Proc)
      raise ArgumentError, "bad region bindings" unless exact_keys?(bindings,*ITEM_SPECS.keys)
      @bindings = bindings.transform_values { |b| validate_binding(b) }.freeze
      raise ArgumentError, "reused event id, event or approach cell" unless
        @bindings.values.map { |b| b[:id] }.uniq.size == ITEM_SPECS.size &&
        @bindings.values.flat_map { |b| b.values_at(:xy,:approach) }.uniq.size == 2*ITEM_SPECS.size
      @revision, @attest_scene, @read_weald_receipt = revision.dup.freeze,attest_scene,read_weald_receipt
      @claiming = false
    end

    def binding_digest
      require "digest"
      rows = ITEM_SPECS.keys.map do |key|
        row = @bindings.fetch(key)
        [key,row[:id],*row[:xy],*row[:approach],row[:direction]].join(",")
      end
      Digest::SHA256.hexdigest(([MAP_ID,@revision] + rows).join("\n"))
    end

    # Native Action page should hide this pickup using its durable predicate after
    # :granted, never on :bag_refused, :not_ready, or a false add. No erase or
    # self-switch is performed here. The receipt only affects that same player.
    def claim!(key, interpreter)
      return :wrong_contact if !ITEM_SPECS.key?(key) || !valid_contact?(key,interpreter)
      return :busy if @claiming
      identity = eligible_owner
      return :not_ready unless identity
      owner,starter_id = identity
      meta,player,bag = $PokemonGlobal,$player,$bag
      before_state = read_state(meta,owner,starter_id)
      return :bad_state if before_state == :malformed
      entries = before_state ? before_state[:items] : {}
      return :already_taken if entries.key?(key)
      return :bad_bag unless bag && GameData::Item.try_get(ITEM_SPECS.fetch(key)[:item])
      item, qty = ITEM_SPECS.fetch(key).values_at(:item,:quantity)
      before = bag.quantity(item)
      return :bad_bag unless before.is_a?(Integer) && before >= 0
      receipt = {schema: VERSION,owner_id: owner,starter_personal_id: starter_id,
                 items: entries.merge(key => {item:item,quantity:qty}.freeze).freeze}.freeze
      @claiming = true
      begin
        added = bag.add_all(item,qty)
        count = bag.quantity(item)
        same_context = player.equal?($player) && meta.equal?($PokemonGlobal) && bag.equal?($bag) &&
          eligible_owner == identity && valid_contact?(key,interpreter) &&
          read_state(meta,owner,starter_id).equal?(before_state)
        if added == false && count == before && same_context
          return :bag_refused
        end
        unless added == true && count == before+qty && same_context
          raise "unexpected native bag mutation or route pickup context changed"
        end
        meta.instance_variable_set(STATE_IVAR,receipt)
      rescue StandardError
        # Do not roll an incorrect positive delta into a durable receipt.
        # Essentials add_all is synchronous and all-or-nothing; this check also
        # handles a mispatch which reports success/false after a partial insert.
        extra = bag.quantity(item)-before
        if extra > 0
          raise "route pickup rollback failed" unless bag.remove_all(item,extra) &&
            bag.quantity(item)==before
        elsif extra < 0
          raise "route pickup helper unexpectedly removed existing items"
        end
        raise
      ensure
        @claiming = false
      end
      :granted
    end

    def picked_up?(key)
      identity = eligible_owner
      return false unless identity && ITEM_SPECS.key?(key)
      record = read_state($PokemonGlobal,*identity)
      !!(record && record != :malformed && record[:items].key?(key))
    end

    private

    def validate_binding(row)
      raise ArgumentError, "wrong route binding" unless exact_keys?(row,:approach,:direction,:id,:xy) &&
        row[:id].is_a?(Integer) && row[:id] > 0
      xy,approach = row.values_at(:xy,:approach)
      [xy,approach].each do |point|
        raise ArgumentError, "point outside route interior" unless point.is_a?(Array) && point.size == 2 &&
          point.all? { |v| v.is_a?(Integer) } && point[0].between?(1,SIZE[0]-2) &&
          point[1].between?(1,SIZE[1]-2) && !SEALED_CAPS.include?(point)
      end
      v = VECTORS[row[:direction]]
      raise ArgumentError, "not facing adjacent item" unless v && xy == [approach[0]+v[0],approach[1]+v[1]]
      {id:row[:id], xy:xy.dup.freeze, approach:approach.dup.freeze, direction:row[:direction]}.freeze
    end

    def valid_contact?(key, interpreter)
      return false unless $game_map && $game_player && $game_system &&
        interpreter && interpreter.equal?($game_system.map_interpreter) && interpreter.running?
      b = @bindings.fetch(key)
      return false unless $game_map.map_id == MAP_ID && [$game_map.width,$game_map.height] == SIZE &&
        [$game_player.x,$game_player.y,$game_player.direction] == b[:approach]+[b[:direction]] &&
        @attest_scene.call($game_map,@revision,@bindings) == true
      event = $game_map.events[b[:id]]
      return false unless event && interpreter.get_self.equal?(event) &&
        event.name == ITEM_SPECS.fetch(key)[:event_name] && event.trigger == 0 &&
        event.map_id == MAP_ID && [event.x,event.y] == b[:xy]
      # Essentials 21.1 setup passes the native event list by reference. A map
      # event object alone is not enough: no parallel/common/copied list qualifies.
      event.list.is_a?(Array) && interpreter.instance_variable_get(:@list).equal?(event.list)
    end

    def eligible_owner
      return nil unless $player && $player.id.is_a?(Integer) && $PokemonGlobal &&
        defined?(BlueGalarApprovedOpening) && BlueGalarApprovedOpening.phase == :granted
      starter = BlueGalarApprovedOpening.starter_receipt
      return nil unless starter && starter[:owner_id] == $player.id && valid_u32?(starter[:personal_id])
      milestone = @read_weald_receipt.call($PokemonGlobal)
      return nil unless exact_keys?(milestone,:milestone,:owner_id,:schema,:starter_personal_id) &&
        milestone[:schema].eql?(VERSION) && milestone[:milestone] == WEALD_MILESTONE &&
        milestone[:owner_id].eql?($player.id) && milestone[:starter_personal_id].eql?(starter[:personal_id])
      [$player.id,starter[:personal_id]]
    end

    def valid_u32?(n)
      n.is_a?(Integer) && n.between?(0,0xffff_ffff)
    end

    def read_state(meta,owner,starter_id)
      return nil unless meta.instance_variable_defined?(STATE_IVAR)
      r = meta.instance_variable_get(STATE_IVAR)
      return :malformed unless exact_keys?(r,:items,:owner_id,:schema,:starter_personal_id) &&
        r[:schema].eql?(VERSION) && r[:owner_id].eql?(owner) && r[:starter_personal_id].eql?(starter_id) &&
        r[:items].is_a?(Hash) && !r[:items].empty?
      valid = r[:items].all? do |k,v|
        spec = ITEM_SPECS[k]
        spec && exact_keys?(v,:item,:quantity) && v[:item] == spec[:item] && v[:quantity].eql?(spec[:quantity])
      end
      valid ? r : :malformed
    end

    def exact_keys?(hash,*keys)
      hash.is_a?(Hash) && hash.size == keys.size && keys.all? { |key| hash.key?(key) }
    end
  end
  private_constant :Contract
end

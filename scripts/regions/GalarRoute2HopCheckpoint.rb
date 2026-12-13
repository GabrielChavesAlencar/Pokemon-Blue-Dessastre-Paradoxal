# Native Route 2 Hop bridge. Dormant until a signed exact map/interpreter
# binding is supplied. A real battle receipt is separate from the key item:
# a failed bag insertion must never replay the fight or pay the prize twice.
module BlueGalarRoute2HopCheckpoint
  BATTLE_STORE=:@blue_galar_route02_hop_outdoor_battle_v1
  GIFT_STORE=:@blue_galar_route02_endorsement_v1
  TYPE=:BLUE_GALAR_R02_HOP
  ITEM=:BLUE_GALAR_ENDORSEMENT
  MAP_ID=7012
  EVENT="GALAR_R02_HOP_YARD".freeze
  PINS={}.freeze
  PARTY_PREFIX=[[:WOOLOO,6,[:TACKLE,:GROWL].freeze].freeze,[:ROOKIDEE,5,[:LEER,:PECK].freeze].freeze].freeze
  STARTERS={
    GROOKEY:[0,:SOBBLE,[:POUND,:GROWL,:WATERGUN].freeze].freeze,
    SCORBUNNY:[1,:GROOKEY,[:SCRATCH,:GROWL,:BRANCHPOKE].freeze].freeze,
    SOBBLE:[2,:SCORBUNNY,[:TACKLE,:GROWL,:EMBER].freeze].freeze
  }.freeze
  def self.configure!(revision:,authenticate:)
    raise "no authenticated Route 2 Hop binding" unless PINS.key?(revision) &&
      authenticate.is_a?(Proc) && !@active
    @active=Bridge.new(authenticate)
  end
  def self.active
    @active
  end
  # Use only at the existing narrow authored-team exception boundary. The
  # scope rejects any reused trainer ID, clone, ordinary route fight or map.
  def self.authored_opponents?(foes)
    @active && @active.authored_opponents?(foes)
  end
  def self.authored_payout?(trainer)
    @active && @active.authored_opponents?([trainer])
  end

  class Bridge
    def initialize(authenticate)
      @authenticate=authenticate
    end
    def outcome(owner,interpreter)
      return nil unless contact?(owner,interpreter) && !@running
      @running=true
      begin
        result=read_battle(owner)
        if !result && owner[1].instance_variable_defined?(BATTLE_STORE)
          return nil # Old/cross-owner/malformed proof cannot trigger a repeat.
        end
        result ||= battle(owner,interpreter)
        return nil unless result && contact?(owner,interpreter)
        return nil unless endorsement!(owner,interpreter)
        {owner:owner[2],starter_id:owner[3],action: :hop_outdoors,
         outcome:result[:decision],team:result[:team],cash:result[:base_reward],
         native_money_change:result[:observed_cash],
         endorsement: :native_given}.freeze
      ensure
        @running=false
      end
    end
    def authored_opponents?(foes)
      list=Array(foes)
      !!(@match && list.size==1 && list.first.equal?(@match[:foe]) &&
         contact?(@match[:owner],@match[:interpreter]))
    end
    private
    def signed_owner?(owner)
      owner.is_a?(Array) && owner.size==5 &&
        $player && $PokemonGlobal && owner[0].equal?($player) &&
        owner[1].equal?($PokemonGlobal) && owner[2]==$player.id && owner[3].is_a?(Integer) &&
        STARTERS.key?(owner[4])
    end
    def contact?(owner,i)
      return false unless signed_owner?(owner) && $game_map && $game_map.map_id==MAP_ID &&
        $game_system && i && i.equal?($game_system.map_interpreter) && i.running?
      actor=i.get_self
      actor && actor.name==EVENT && actor.trigger==0 && $game_map.events[actor.id].equal?(actor) &&
        actor.list.equal?(i.instance_variable_get(:@list)) &&
        @authenticate.call($game_map,i,owner)==true
    end
    def read_battle(owner)
      raw=owner[1].instance_variable_get(BATTLE_STORE)
      expected=[[:WOOLOO,6],[:ROOKIDEE,5],[STARTERS.fetch(owner[4])[1],8]]
      return nil unless raw.is_a?(Hash) && raw.keys.sort==[:schema,:owner,:starter,:decision,:team,:observed_cash,:base_reward].sort &&
        raw.values_at(:schema,:owner,:starter)==[1,*owner[2,2]] && [1,2].include?(raw[:decision]) &&
        raw[:team]==expected && raw[:observed_cash].is_a?(Integer) &&
        raw[:base_reward]==(raw[:decision]==1 ? 640 : 0)
      raw
    end
    def battle(owner,interpreter)
      variety,species,moves=STARTERS.fetch(owner[4])
      record=GameData::Trainer.try_get(TYPE,"Hop",variety)
      return nil unless record && record.items.empty? && record.pokemon.length==3
      type=GameData::TrainerType.try_get(TYPE)
      return nil unless type && type.base_money==80
      foe=record.to_trainer
      rows=foe.party.map{|m|[m.species,m.level,m.moves.map(&:id)]}
      return nil unless rows==[*PARTY_PREFIX,[species,8,moves]] && foe.trainer_type==TYPE &&
        foe.items.empty? && $player.party.any?(&:able?)
      return nil unless pbConfirmMessage("Hop: Bora batalhar? Dessa vez meu time cresceu!".dup)
      return nil unless contact?(owner,interpreter)
      before=$player.money
      @match={owner:owner,interpreter:interpreter,foe:foe,results:[]}
      EventHandlers.add(:on_end_battle,:blue_galar_native_route2_hop,proc do |decision,can_lose|
        @match[:results]<<decision if @match && can_lose &&
          contact?(@match[:owner],@match[:interpreter])
      end)
      setBattleRule("single","canLose","cannotRun","setStyle","outcomeVar",0)
      won=TrainerBattle.start(foe)
      observed=@match[:results]
      return nil unless observed.size==1 && [1,2].include?(observed.first) &&
        won==(observed.first==1) && contact?(owner,interpreter)
      raw={schema:1,owner:owner[2],starter:owner[3],decision:observed.first,
           team:rows.map{|x|x.first(2).freeze}.freeze,base_reward:won ? type.base_money*rows.map{|m|m[1]}.max : 0,
           observed_cash:$player.money-before}.freeze
      owner[1].instance_variable_set(BATTLE_STORE,raw)
      raw
    ensure
      if @match
        EventHandlers.remove(:on_end_battle,:blue_galar_native_route2_hop)
        @match=nil
      end
    end
    def endorsement!(owner,interpreter)
      meta=owner[1]
      bag=$bag
      return false unless bag && GameData::Item.try_get(ITEM) && contact?(owner,interpreter)
      old=meta.instance_variable_get(GIFT_STORE)
      if meta.instance_variable_defined?(GIFT_STORE)
        return old==[1,*owner[2,2],ITEM] && bag.quantity(ITEM)==1
      end
      need=bag.quantity(ITEM)
      return false unless need==0 # An unexplained preexisting key cannot sign this battle.
      pbMessage("Leon: Vocês dois têm potencial. Esta carta é o meu endosso para o Desafio de Ginásios.".dup)
      return false unless contact?(owner,interpreter) && bag.equal?($bag)
      result=bag.add_all(ITEM,1)
      got=bag.quantity(ITEM)
      return false if result==false && got==0
      unless result==true && got==1 && contact?(owner,interpreter) && bag.equal?($bag)
        raise "Could not roll back scoped Endorsement" if got>0 && (!bag.remove_all(ITEM,got) || bag.quantity(ITEM)!=0)
        raise "Invalid native Endorsement recipient"
      end
      meta.instance_variable_set(GIFT_STORE,[1,*owner[2,2],ITEM].freeze)
      true
    end
  end
  private_constant :Bridge
end

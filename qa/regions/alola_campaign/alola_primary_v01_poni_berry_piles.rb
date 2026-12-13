# frozen_string_literal: true
require_relative "alola_primary_v01_poni_pickups"
module BlueAlolaV01PoniBerryPiles
  P=BlueAlolaV01PoniWilds
  X=P::X
  L=P::L
  A=P::A
  INV=P::P::INV
  FIELD=:@blue_alola_v01_poni_berry_days
  HOOK=:blue_alola_v01_poni_berry_wild_end
  ACTORS={
    nw:[14,[9,7],[9,8],"Frutífera noroeste de Poni"],
    north:[15,[25,16],[25,17],"Frutífera central de Poni"],
    ne:[16,[44,11],[44,12],"Frutífera nordeste de Poni"],
  }.freeze
  BERRIES={
    nw:[ :SALACBERRY, %i[CHILANBERRY CHARTIBERRY CHOPLEBERRY COLBURBERRY OCCABERRY SHUCABERRY] ],
    north:[ :PETAYABERRY, %i[PASSHOBERRY ROSELIBERRY BABIRIBERRY YACHEBERRY PAYAPABERRY WACANBERRY] ],
    ne:[ :LIECHIBERRY, %i[RINDOBERRY COBABERRY KASIBBERRY HABANBERRY KEBIABERRY TANGABERRY] ],
  }.freeze
  class << self
    attr_reader :outcome,:battle_key
    def active?; !!@battle_key; end
    def say(line); pbMessage(line.dup); end
    def stamp
      t=pbGetTimeNow
      t.year*366+t.yday
    end
    def state
      return nil unless P.ready?
      r=$PokemonGlobal.instance_variable_get(FIELD) || {}
      r if r.is_a?(Hash) && (r.keys-ACTORS.keys).empty? &&
        r.values.all? { |v| v.is_a?(Array) && v.length==2 && v[0].is_a?(Integer) && [:clear,:collected].include?(v[1]) }
    end
    def set(row,tag,d,state)
      $PokemonGlobal.instance_variable_set(FIELD,row.merge(tag=>[d,state]))
    end
    def owns?(tag)
      i,xy,st,label=ACTORS.fetch(tag)
      e=X.actor(6074,[52,43],i,xy,st,8,"Alola V01: "+label)
      e && e.character_name.empty? &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoniBerryPiles.pick(:#{tag})"],[]])
    end
    def daily(tag,d)
      rare,pool=BERRIES.fetch(tag)
      seed=($player.id.to_i ^ (d*73) ^ (ACTORS[tag][0]*1217)) & 0xFFFFFFFF
      rng=Random.new(seed)
      large=rng.rand(3)==0
      qty=large ? 4+rng.rand(2) : 3
      # USUM pool and quantities; size frequency is an adaptation, not extracted ROM odds.
      first=large ? [rare] : []
      rest=Array.new(qty-first.size) { pool[rng.rand(pool.size)] }
      [first+rest,41+rng.rand(4)]
    end
    def battle(tag,lv,row)
      armed=false
      return :unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::Species.exists?(:CRABRAWLER)
      p=Pokemon.new(:CRABRAWLER,lv)
      say("Um Crabrawler saltou da pilha de frutas!")
      @battle_key=tag
      armed=true
      receipt=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| receipt=[d,can_lose] })
      setBattleRule("single","canlose","nososbattle","outcomevar",-1)
      d=WildBattle.start_core(p)
      A.need(receipt==[d,true] && state==row && owns?(tag),"Poni berry ambush lost its real location or native result")
      return :retry if [2,3].include?(d)
      A.need([1,4].include?(d),"Poni berries did not follow a native win or capture")
      :clear
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle_key=nil
      end
    end
    def give(items)
      before=INV.inventory
      added={}
      items.tally.each do |id,n|
        unless $bag.can_add?(id,n) && $bag.add(id,n)
          added.each { |a,count| $bag.remove(a,count) }
          A.need(INV.inventory==before,"Poni daily berry transaction was not rolled back")
          return false
        end
        added[id]=n
      end
      needed=before.dup
      added.each { |id,n| needed[id]=needed.fetch(id,0)+n }
      A.need(INV.inventory==needed,"Poni berries did not match the saved daily pile")
      true
    end
    def pick(tag)
      @outcome=:blocked
      row=state
      return unless row && ACTORS.key?(tag) && owns?(tag)
      date=stamp
      last=row[tag]
      return @outcome=:clock_back if last && last[0]>date
      return @outcome=:already_today if last==[date,:collected]
      items,lv=daily(tag,date)
      return @outcome=:missing_catalog unless items.all? { |id| GameData::Item.exists?(id) }
      unless last==[date,:clear]
        result=battle(tag,lv,row)
        return @outcome=result unless result==:clear
        set(row,tag,date,:clear)
        row=self.state
      end
      return @outcome=:bag_full unless give(items)
      set(row,tag,date,:collected)
      say("Você recolheu #{items.size} frutas desta pilha.")
      @outcome=:collected
    end
  end
end

# frozen_string_literal: true
# Exact Android POCO preview only. No PBS writes, starters, saves, or map replacements.
module BluePocoPreviewWild
  MAPS = [6010, 6027, 7000, 7011, 7001].freeze
  ALOLA_CSV = "Data/alola-primary-v01-6010-zones.csv"
  ALOLA_SHA = "8f381ea7a21ce41ecf36d566cce89baeff73892f3e856dfd7eda0a4f8fe7bb33"
  ALOLA_ZONES = {"west_and_near_iki"=>12, "outskirts"=>66}.freeze
  RATE = 21 # Essentials land cadence, not an original-console step rate.
  # Exact terrain-role census of the verified POCO archive: Map7011 c03c25d1..., slot 259.
  GALAR_CELLS = [[19,6],[20,6],[21,6],[22,6],[18,7],[19,7],[20,7],[21,7],[23,7],[22,8],[23,8],[24,8],
    [23,9],[24,9],[25,9],[24,10],[25,10],[26,10],[25,11],[24,16],[25,16],[26,16],[23,17],[24,17],
    [25,17],[19,18],[22,18],[23,18],[24,18],[16,19],[17,19],[18,19],[19,19],[20,19],[22,19],[16,20],
    [17,20],[18,20],[19,20],[20,20],[16,21],[17,21]].to_h{|xy| [xy.freeze,true]}.freeze
  GALAR_HIDDEN = [[:SKWOVET,40,2,5],[:BLIPBUG,30,2,5],[:CATERPIE,15,2,5],
                  [:GRUBBIN,10,2,5],[:HOOTHOOT,5,2,5]].map(&:freeze).freeze

  def self.install!
    return true if @bound
    return false unless BlueKalosAndroidBoot.owned? && BlueGalarAndroidPreview.bound?
    crypto = BlueMapIDKalosStartSeal.crypto
    return false unless crypto && File.file?(ALOLA_CSV) && !File.symlink?(ALOLA_CSV) &&
      crypto.sha256(File.binread(ALOLA_CSV)) == ALOLA_SHA
    # Read-only using the already vetted zone parser; do not install its persistent overlay.
    AlolaPrimaryZones.load_table(ALOLA_CSV)
    cells = AlolaPrimaryZones.instance_variable_get(:@cells)
    rows = AlolaPrimaryZones.instance_variable_get(:@rows)
    return false unless cells.is_a?(Hash) && cells.values.tally == ALOLA_ZONES &&
      rows.is_a?(Hash) && rows.size == 4 && rows.values.all?{|table| table.sum(&:first)==100}
    @alola_cells = cells.to_h{|xy,z| [xy.dup.freeze,z.dup.freeze]}.freeze
    @alola_rows = rows.to_h{|k,v| [k.dup.freeze,v.map{|r|r.dup.freeze}.freeze]}.freeze
    @galar_rows = GALAR_HIDDEN.map do |id,weight,lo,hi|
      species = GameData::Species.try_get(id)
      return false unless species && species.id == id && species.form == 0
      [weight,id,lo,hi].freeze
    end.freeze
    return false unless @galar_rows.sum(&:first)==100 && GameData::EncounterType.exists?(:Land) &&
      defined?(BlueCampaign) && defined?(BlueStory)
    BlueAlolaSharedAndroid.singleton_class.prepend(AlolaUseOverlay)
    Game_Player.prepend(PlayerStep)
    Object.prepend(Steps)
    Object.prepend(StockGeneration)
    Battle.prepend(StockTeam)
    BlueCampaign.singleton_class.prepend(StockCampaign)
    BlueStory.singleton_class.prepend(StockStory)
    @bound = true
  rescue StandardError
    false
  end

  # New Game must not prepend the old mutable Land overlay after this code.
  module AlolaUseOverlay
    def load_encounters_once!
      return true if BluePocoPreviewWild.installed?
      super
    end
  end

  def self.installed?; @bound==true; end

  def self.realm
    return nil unless @bound && $game_map
    case $game_map.map_id
    when 6010,6027
      :alola if BlueAlolaSharedAndroid.visiting? || BlueAlolaSharedAndroid.new_game?
    when 7000,7011,7001
      :galar if BlueGalarAndroidVisit.active? || BlueGalarAndroidPreview.initialized?
    end
  end

  def self.begin_step(actor)
    return nil unless realm && actor.equal?($game_player) && actor.instance_variable_get(:@moved_this_frame)==true &&
      actor.instance_variable_get(:@bumping)!=true && !actor.moving? && !actor.jumping? &&
      !actor.move_route_forcing && $PokemonGlobal && !$PokemonGlobal.forced_movement? && $player && $game_temp
    x,y = actor.x,actor.y
    px,py = actor.instance_variable_get(:@move_initial_x),actor.instance_variable_get(:@move_initial_y)
    return nil unless px.is_a?(Integer)&&py.is_a?(Integer)&&(x-px).abs+(y-py).abs==1
    [$game_map,actor,$player,$PokemonGlobal,$game_temp,[x,y].freeze,false]
  end

  module PlayerStep
    def update_event_triggering(*args,**kw)
      prior = BluePocoPreviewWild.step
      BluePocoPreviewWild.step = BluePocoPreviewWild.begin_step(self)
      super
    ensure
      BluePocoPreviewWild.step = prior
    end
  end
  class << self
    attr_accessor :step
  end

  def self.galar_cells(map)
    return @galar_cells if @galar_map.equal?(map)
    return nil unless [map.width,map.height]==[30,26]
    all = {}
    map.height.times do |y|
      map.width.times do |x|
        terrain = map.terrain_tag(x,y)
        all[[x,y].freeze] = true if terrain && terrain.id==:TallGrass &&
          terrain.id_number==10 && terrain.land_wild_encounters==true
      end
    end
    return nil unless all==GALAR_CELLS
    @galar_map,@galar_cells=map,all.freeze
    @galar_cells
  end

  def self.rows
    s=@step
    return nil unless s && !s[6] && s[0].equal?($game_map) && s[1].equal?($game_player) &&
      s[2].equal?($player) && s[3].equal?($PokemonGlobal) && s[4].equal?($game_temp) &&
      s[5]==[$game_player.x,$game_player.y]
    s[6]=true
    return nil unless $player.able_pokemon_count>0 && !$PokemonGlobal.surfing &&
      !$PokemonGlobal.diving && !$PokemonGlobal.partner && !$game_temp.in_battle &&
      !$game_temp.player_transferring && !$game_temp.message_window_showing &&
      !$game_system.encounter_disabled
    x,y=s[5]
    tag=$game_map.terrain_tag(x,y)
    return nil unless tag && tag.land_wild_encounters && !tag.ice
    case realm
    when :alola
      return nil unless $game_map.map_id==6010 && AlolaStarterEvent.primary_layout? &&
        (BlueAlolaSharedAndroid.visiting? ||
         (BlueAlolaSharedAndroid.new_game? && AlolaPrimaryZones.starter_selected?))
      z=@alola_cells[[x,y]]
      @alola_rows[[z,PBDayNight.isNight?(pbGetTimeNow) ? "night" : "day"]] if z
    when :galar
      return nil unless $game_map.map_id==7011 && BlueGalarAndroidVisit.active?
      @galar_rows if galar_cells($game_map)&.key?([x,y])
    end
  end

  # Run existing odds, innate modifiers, repel and weighted Land selection
  # for this one completed step without writing the stock encounter registry.
  def self.roll(enc,rows,repel)
    old_rates = enc.instance_variable_get(:@step_chances)
    old_tables = enc.instance_variable_get(:@encounter_tables)
    return nil unless old_rates.is_a?(Hash)&&old_tables.is_a?(Hash)
    rates = {Land:RATE}
    tables = {Land:rows.map(&:dup)}
    begin
      enc.instance_variable_set(:@step_chances,rates)
      enc.instance_variable_set(:@encounter_tables,tables)
      return nil unless enc.encounter_possible_here? && enc.encounter_triggered?(:Land,repel)
      result=enc.choose_wild_pokemon(:Land)
      return nil unless result.is_a?(Array) && result.length==2 && result[1].is_a?(Integer) &&
        # Native flutes can adjust level but no other script may replace the authored species.
        rows.any?{|r|r[1]==result[0]}
      result if enc.allow_encounter?(result,repel)
    ensure
      enc.instance_variable_set(:@step_chances,old_rates) if enc.instance_variable_get(:@step_chances).equal?(rates)
      enc.instance_variable_set(:@encounter_tables,old_tables) if enc.instance_variable_get(:@encounter_tables).equal?(tables)
    end
  end

  module Steps
    def pbBattleOnStepTaken(repel,*args,**kw)
      return super unless BluePocoPreviewWild.realm
      temp = $game_temp
      return if !temp || !$PokemonEncounters
      rows = BluePocoPreviewWild.rows
      return unless rows
      return unless temp.battle_rules.is_a?(Hash) && temp.battle_rules.empty?
      # Safari/Bug Contest/Radar and roamer override handlers are not preview content.
      return if (defined?(pbInSafari?) && pbInSafari?) ||
                (defined?(pbInBugContest?) && pbInBugContest?) ||
                (defined?(pbPokeRadarOnShakingGrass) && pbPokeRadarOnShakingGrass)
      old_type = temp.encounter_type
      old_force = temp.force_single_battle
      begin
        chosen=BluePocoPreviewWild.roll($PokemonEncounters,rows,repel)
        return unless chosen
        temp.encounter_type=:Land
        temp.force_single_battle=true
        $PokemonEncounters.reset_step_count
        BluePocoPreviewWild.fight(chosen,temp)
      ensure
        if temp.equal?($game_temp)
          temp.encounter_type=old_type
          temp.force_single_battle=old_force
        end
      end
    end
    def pbEncounter(*args,**kw)
      return false if BluePocoPreviewWild.realm
      super
    end
    private :pbBattleOnStepTaken, :pbEncounter
  end

  def self.fight(chosen,temp)
    return if @fight || temp.in_battle || !$player || $player.able_pokemon_count==0
    token = [temp,$game_map,$player,chosen].freeze
    @fight = token
    foe = stock_scope { pbGenerateWildPokemon(*chosen) }
    return unless foe && foe.species==GameData::Species.get(chosen[0]).species &&
      foe.form==GameData::Species.get(chosen[0]).form && foe.level==chosen[1]
    # A preview loss heals in place using the engine's canLose path; it cannot
    # black out to the old region and strand the verified return point.
    rule_keys = %w[size canLose outcomeVar]
    begin
      setBattleRule("single","canLose","outcomeVar",0)
      WildBattle.start(foe,can_override:false)
      temp.encounter_triggered=true if temp.equal?($game_temp)
    ensure
      # This frame only starts with an empty rule hash. Never delete unrelated keys.
      rule_keys.each{|k| temp.battle_rules.delete(k)} if temp.equal?($game_temp)
    end
  ensure
    @fight=nil if token && @fight.equal?(token)
  end

  def self.stock_scope
    before=@stock_scope
    @stock_scope=true
    yield
  ensure
    @stock_scope=before
  end
  def self.stock?; @stock_scope==true; end
  def self.fighting?; @fight && @fight[0].equal?($game_temp) &&
    @fight[1].equal?($game_map) && @fight[2].equal?($player); end

  module StockGeneration
    def pbGenerateWildPokemon(*args,**kw)
      return super unless BluePocoPreviewWild.fighting?
      BluePocoPreviewWild.stock_scope { super }
    end
    private :pbGenerateWildPokemon
  end
  module StockTeam
    def initialize(*args,**kw)
      return super unless BluePocoPreviewWild.fighting?
      BluePocoPreviewWild.stock_scope { super }
    end
    private :initialize
  end
  module StockCampaign
    def active?(*args,**kw); return false if BluePocoPreviewWild.stock?; super; end
  end
  module StockStory
    def enabled?(*args,**kw); return false if BluePocoPreviewWild.stock?; super; end
  end
end

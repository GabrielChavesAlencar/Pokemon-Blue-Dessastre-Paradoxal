# Optional independent activation after Story candidate, no DLC.
module MapIDGalarPendingChloe
  STATE=:@blue_galar_pending_chloe_v1
  DATA=MapIDGalarPending25Teams::CHLOE
  ID=10875
  # Axew's Eye 7044 deliberately not included: native island landing unproved.
  ANCHORS={7039=>[73,20],7042=>[20,9],7049=>[21,2],7050=>[24,4],7046=>[11,2],7051=>[14,2]}.freeze
  NORTH=[7049,7050,7051].freeze
  SPRITE="NPC_SWSH_Pokemon_Breeder_Woman"
  def self.context?;@active==true && MapIDGalarPendingStory.context?;end
  def self.state
    return nil unless context? && $player && $PokemonGlobal
    s=$PokemonGlobal.instance_variable_get(STATE)
    if s.nil?
      s={owner:$player.id,visited:[],location:nil,last:nil,wins:0}
      $PokemonGlobal.instance_variable_set(STATE,s)
    end
    return nil unless s.is_a?(Hash) && s[:owner]==$player.id && s[:visited].is_a?(Array) && s[:wins].is_a?(Integer)
    s
  end
  def self.eligible?(id)
    ANCHORS.key?(id) && (!NORTH.include?(id) || MapIDGalarPendingStory.achievements.include?("FIRE"))
  end
  # The native Galar registry has eight badges, no CHAMPION milestone.
  # Read the exact signed-by-native local-title identity, including after a
  # reload in Wild Area before Finale modules are lazily mounted again.
  def self.champion_persisted?
    return false unless $PokemonGlobal && $player
    g=$PokemonGlobal;owner=$player.id
    s=g.instance_variable_get(:@mapid_galar_finale_v1)
    return false unless s.is_a?(Hash) && s[:owner]==owner && s[:done].is_a?(Hash) && s[:done][:leon]==true
    r=s[:receipts] && s[:receipts][:leon]
    return false unless r.is_a?(Hash) && r[:owner]==owner && r[:action]==:leon && r[:kind]==:trainer &&
      r[:native]==true && r[:role]==:wyndon_arena && r[:result]==:win && r[:decision]==1 &&
      r[:enemy_names]==["Leon"] && r[:team_key]=="leon_#{s[:starter].to_s.downcase}"
    t=g.instance_variable_get(:@mapid_galar_champion_title_v1);reg=g.blue_regions
    reg.is_a?(Hash) && reg["leagues"].is_a?(Array) && reg["leagues"].include?("GALAR") &&
      t.is_a?(Hash) && t[:schema]==1 && t[:owner]==owner && t[:region]=="GALAR" &&
      t[:title]=="GALAR_CHAMPION" && t[:battle]==r[:team_key]
  end
  def self.champion?
    if defined?(MapIDGalarFinale::NativeLocalTitle)
      return MapIDGalarFinale::NativeLocalTitle.owned?($PokemonGlobal,$player.id)
    end
    champion_persisted?
  end
  def self.row
    a=MapIDGalarPendingStory.achievements
    DATA[champion? ? 2 : a.include?("FIRE") ? 1 : 0]
  end
  def self.enter
    s=state;return unless s && $game_map && $game_player
    id=$game_map.map_id;return unless eligible?(id) && !$game_map.instance_variable_get(:@blue_lab_terrain_probe)
    s[:visited]<<id unless s[:visited].include?(id)
    if !s[:location] && id!=s[:last]
      s[:location]=id
    end
    inject($game_map,id)
  end
  def self.inject(map,id)
    s=state
    return unless s && s[:location]==id && s[:visited].include?(id) && eligible?(id)
    return if map.instance_variable_get(:@blue_lab_terrain_probe)
    xy=ANCHORS.fetch(id)
    MapIDGalarFirstGym.event(map,id,ID,xy,"Galar Roaming Chloe","MapIDGalarPendingChloe.interact(self)",SPRITE,0)
  end
  module Engine
    def setup(id,*args,&block)
      r=super
      MapIDGalarPendingChloe.inject(self,id)
      r
    end
  end
  def self.scoped_loss?
    @busy && $game_map && @battle_map==$game_map.map_id && ANCHORS.key?(@battle_map)
  end
  module Blackout
    def prepare(battle)
      return if MapIDGalarPendingChloe.scoped_loss?
      super
    end
  end
  def self.interact(i)
    s=state;return false unless s && $game_map && $game_player && $game_temp && !$game_temp.in_battle && !@busy
    id=$game_map.map_id
    return false unless s[:location]==id && s[:visited].include?(id) && eligible?(id) &&
      MapIDGalarFirstGym.contact(i,id,ID,ANCHORS[id],"Galar Roaming Chloe") && $player.able_pokemon_count>0
    @busy=true;@battle_map=id
    prior=$PokemonGlobal.partner
    begin
      setBattleRule("single","nopartner","canLose","outcome",-1)
      result=MapIDGalarPendingStory.scoped_start(MapIDGalarPendingStory.foe(row,@ids))
      return false unless state.equal?(s)
      if result==1
        s[:wins]+=1;s[:last]=id
        eligible=s[:visited].select{|mid|eligible?(mid)}
        pos=eligible.index(id)
        s[:location]=eligible.size<2 ? nil : eligible[(pos+1) % eligible.size]
        event=$game_map.events[ID]
        event.erase if event && event.name=="Galar Roaming Chloe"
        pbMessage("Chloe: Nos vemos em outra area!")
        true
      elsif result==2
        $player.party.each(&:heal)
        pbMessage("Chloe: Sua equipe foi restaurada.")
        false
      else
        false
      end
    ensure
      $PokemonGlobal.partner=prior;$game_temp.clear_battle_rules
      @busy=false;@battle_map=nil
    end
  end
  def self.activate!
    return true if @active
    raise "Story prerequisite" unless MapIDGalarPendingStory.active?
    raise "Chloe sprite absent" unless File.file?("Graphics/Characters/#{SPRITE}.png")
    @ids=MapIDGalarPendingStory.register_rows!(DATA,132)
    Game_Map.prepend(Engine)
    PaldeaBlackoutTravelQA.singleton_class.prepend(Blackout) if defined?(PaldeaBlackoutTravelQA)
    EventHandlers.add(:on_enter_map,:blue_galar_pending_chloe,proc {|_old|MapIDGalarPendingChloe.enter})
    @active=true
  end
end






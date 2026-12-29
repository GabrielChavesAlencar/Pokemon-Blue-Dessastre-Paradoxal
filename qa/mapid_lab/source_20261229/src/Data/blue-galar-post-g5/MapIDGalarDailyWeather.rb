# INACTIVE candidate. Original special dates + documented deterministic ordinary-day
# adaptation. No game files loaded or changed until explicit boot installation.
module MapIDGalarDailyWeather
  extend self
  MAPS={7039=>"Rolling Fields",7040=>"Dappled Grove",7041=>"Watchtower Ruins",7042=>"East Lake Axewell",7043=>"West Lake Axewell",7044=>"Axew's Eye",7045=>"South Lake Miloch",7046=>"Giant's Seat",7047=>"North Lake Miloch",7048=>"Motostoke Riverbank",7049=>"Bridge Field",7050=>"Stony Wilderness",7051=>"Dusty Bowl",7052=>"Giant's Mirror",7053=>"Giant's Cap",7054=>"Lake of Outrage",7055=>"Hammerlocke Hills"}.freeze
  TYPES={normal: :None,overcast: :Overcast,rain: :Rain,thunderstorm: :Storm,snow: :Snow,snowstorm: :Blizzard,intense_sun: :Sun,sandstorm: :Sandstorm,fog: :Fog}.freeze
  # Base game's globally shared special dates (no DLC dates).
  SPECIAL={[2,1]=>:snowstorm,[2,29]=>:fog,[3,1]=>:overcast,[4,1]=>:sandstorm,[5,1]=>:normal,[6,1]=>:fog,[7,1]=>:intense_sun,[8,1]=>:intense_sun,[9,1]=>:fog,[10,1]=>:rain,[11,1]=>:thunderstorm,[12,1]=>:snow,[12,25]=>:snow}.freeze
  # Ordinary days: byte-stable date/map hash, uniform across nine categories as
  # a 2D design adaptation, NOT the unknown retail algorithm/probabilities.
  def calendar(day,mid,hammerlocke:,champion:)
    return nil unless MAPS.key?(mid) && day.respond_to?(:year) && day.respond_to?(:month) && day.respond_to?(:day)
    y,m,d=day.year,day.month,day.day
    return nil unless y.is_a?(Integer) && y>0 && (1..12).include?(m) && (1..31).include?(d)
    requested=SPECIAL[[m,d]]
    unless requested
      v=2166136261
      ("%04d-%02d-%02d/%d" % [y,m,d,mid]).each_byte{|b|v=((v^b)*16777619)&0xffffffff}
      requested=TYPES.keys[v%TYPES.length]
    end
    return :snow if requested==:snowstorm && !hammerlocke
    return :intense_sun if requested==:sandstorm && !hammerlocke
    return :normal if requested==:fog && !champion
    requested
  end
  def context?(mid)
    return false unless MAPS.key?(mid) && defined?(MapIDGalarFirstGym) && MapIDGalarFirstGym.context? && $game_map && $game_map.map_id==mid
    meta=$game_map.metadata
    # Existing explicit fixed-weather route/region metadata never overwritten.
    !!(meta && meta.outdoor_map && !meta.weather)
  end
  def hammerlocke?
    return false unless defined?(MapIDGalarFourthGym) && MapIDGalarFourthGym.fire? && $PokemonGlobal
    visits=$PokemonGlobal.visitedMaps
    !!(visits && visits[7005]==true)
  end
  def champion?
    return false unless $PokemonGlobal && $player && $player.id.is_a?(Integer)
    if defined?(MapIDGalarFinale::NativeLocalTitle)
      return MapIDGalarFinale::NativeLocalTitle.owned?($PokemonGlobal,$player.id)
    end
    # Read-only exact same native title proof if finale module not lazily mounted.
    o=$player.id;state=$PokemonGlobal.blue_regions
    return false unless state.is_a?(Hash) && state["leagues"].is_a?(Array) && state["leagues"].include?("GALAR")
    s=$PokemonGlobal.instance_variable_get(:@mapid_galar_finale_v1)
    title=$PokemonGlobal.instance_variable_get(:@mapid_galar_champion_title_v1)
    return false unless s.is_a?(Hash) && s[:schema]==1 && s[:owner]==o && s[:done].is_a?(Hash) && s[:done][:leon]==true && s[:receipts].is_a?(Hash)
    r=s[:receipts][:leon]
    !!(r.is_a?(Hash) && r[:owner]==o && r[:action]==:leon && r[:kind]==:trainer && r[:native]==true &&
       r[:role]==:wyndon_arena && r[:result]==:win && r[:decision]==1 && r[:enemy_names]==["Leon"] &&
       r[:team_key]=="leon_#{s[:starter].to_s.downcase}" && title.is_a?(Hash) &&
       title[:schema]==1 && title[:owner]==o && title[:region]=="GALAR" && title[:title]=="GALAR_CHAMPION" && title[:battle]==r[:team_key])
  end
  def register_overcast!
    if GameData::Weather.exists?(:Overcast)
      raise "Overcast category mismatch" unless GameData::Weather.get(:Overcast).category==:None
      return true
    end
    raise "Overcast native id collision" if GameData::Weather.exists?(90)
    GameData::Weather.register(id: :Overcast,id_number:90,category: :None,tone_proc:proc{|strength|Tone.new(-strength/2,-strength/2,-strength/2,20)})
    raise "Overcast registration mismatch" unless GameData::Weather.get(:Overcast).category==:None
    true
  end
  def safe?
    return false unless $game_map && $game_screen && $game_temp
    return false if $game_temp.in_battle || $game_temp.player_transferring
    return false if $game_map.respond_to?(:interpreter) && $game_map.interpreter && $game_map.interpreter.running?
    true
  end
  def date_now
    Time.now # actual system local date; never modify OS or fake date in production
  end
  def refresh!(enter:false)
    mid=$game_map&&$game_map.map_id
    unless context?(mid)
      @last=nil
      return false
    end
    return false unless safe?
    t=date_now;h=hammerlocke?;c=champion?
    key=[mid,t.year,t.month,t.day,h,c,$player&&$player.id]
    return true if !enter && key==@last
    predicted=calendar(t,mid,hammerlocke:h,champion:c);native=TYPES[predicted]
    return false unless native && GameData::Weather.exists?(native)
    $game_screen.weather(native,9,0) unless $game_screen.weather_type==native
    return false unless $game_screen.weather_type==native
    @last=key.freeze
    true
  end
  # Only Galar Wild Area native wild battles: original Storm electric terrain
  # and Fog misty terrain. Do not replace explicit encounter or trainer rules.
  module BattleWeather
    def prepare_battle(battle)
      value=super
      if $game_map && MapIDGalarDailyWeather.context?($game_map.map_id) &&
        battle.respond_to?(:trainerBattle?) && !battle.trainerBattle? &&
        $game_temp && $game_temp.battle_rules["defaultTerrain"].nil?
        case $game_screen.weather_type
        when :Storm; battle.defaultTerrain=:Electric
        when :Fog; battle.defaultTerrain=:Misty
        end
      end
      value
    end
  end
  def install!
    return true if @installed
    return false unless defined?(GameData::Weather) && defined?(EventHandlers) && defined?(BattleCreationHelperMethods)
    register_overcast!
    EventHandlers.add(:on_enter_map,:mapid_galar_daily_weather,proc{|_old|refresh!(enter:true)})
    # Native maps loaded from saves may not emit transfer on opening. Poll once
    # per second, not every frame and not inside battles/active event scripts.
    EventHandlers.add(:on_frame_update,:mapid_galar_daily_weather,proc{
      now=Time.now.to_i
      if @tick!=now
        @tick=now;refresh!
      end
    })
    BattleCreationHelperMethods.singleton_class.prepend(BattleWeather) unless BattleCreationHelperMethods.singleton_class.ancestors.include?(BattleWeather)
    @installed=true
  end
end

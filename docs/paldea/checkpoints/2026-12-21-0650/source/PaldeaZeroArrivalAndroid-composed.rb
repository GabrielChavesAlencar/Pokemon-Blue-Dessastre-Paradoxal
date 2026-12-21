# Compile-only Android bridge; add only the native Mesagoza debrief event.
module PaldeaZeroArrivalAndroid
  TOWN=8002
  KEY=18
  POS=[49,70].freeze
  NAME="Paldea: The Way Home arrival [QA]".freeze
  BODY="PaldeaAreaZeroReturnScene.credits(@event_id,get_character(0))".freeze

  def self.expected
    event=RPG::Event.new(*POS)
    event.id=KEY
    event.name=NAME
    page=event.pages.fetch(0)
    page.condition.self_switch_valid=true
    page.condition.self_switch_ch="A"
    page.graphic.character_name="NPC_SV_Nemona"
    page.graphic.direction=8
    page.trigger=0
    page.list=[RPG::EventCommand.new(355,0,[BODY]),RPG::EventCommand.new(0,0,[])]
    event
  end

  def self.fingerprint(event)
    page=event.pages.fetch(0)
    [event.id,event.name,event.x,event.y,event.pages.length,page.trigger,
      page.condition.self_switch_valid,page.condition.self_switch_ch,page.graphic.character_name,
      page.graphic.direction,page.list.map{|c| [c.code,c.indent,c.parameters]}]
  end

  def self.merge!(map)
    raise "Mesagoza map geometry changed" unless [map.width,map.height]==[100,89]
    raise "Area Zero arrival conflicts with an existing actor" if map.events.values.any?{|e|
      e.id!=KEY && [e.x,e.y]==POS
    }
    old=map.events[KEY]
    entry=expected
    raise "Area Zero arrival identity changed" if old && fingerprint(old)!=fingerprint(entry)
    map.events[KEY]=entry unless old
    map
  end

  module NativeArrival
    def read_owned_map(id,&reader)
      raw=super
      id==TOWN && PaldeaZeroArrivalAndroid.enabled? ? PaldeaZeroArrivalAndroid.merge!(raw) : raw
    end
  end
  def self.eligible?
    defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(TOWN) &&
      defined?(PaldeaAreaZeroReturnScene) && defined?(PaldeaAndroidPrivateCampaign) &&
      PaldeaIntegrated.approved?(8056)
  end

  def self.prepare!(crypto:,overlay_raw:,overlay_sha:,json:,approved_copy:)
    return false unless approved_copy.equal?(true) && !@ready && eligible? && json.respond_to?(:parse) &&
      crypto.respond_to?(:sha256) && overlay_raw.is_a?(String) && overlay_raw.bytesize <= 100_000 &&
      /\A[a-f0-9]{64}\z/.match?(overlay_sha.to_s) && crypto.sha256(overlay_raw)==overlay_sha
    cfg=json.parse(overlay_raw)
    return false unless cfg["status"]=="OFFLINE_SMALL_OVERLAY_NO_ACTIVATION"
    native="Data/blue-paldea-opening/Map8002.rxdata"
    pin=cfg.fetch("base_android_maps").fetch("8002")
    return false unless File.file?(native) && !File.symlink?(native) &&
      File.size(native) <= 2_000_000 && crypto.sha256(File.binread(native))==pin
    raw=load_data(native)
    return false unless raw.is_a?(RPG::Map)
    merge!(raw)
    @prepared=true
  rescue StandardError, ScriptError
    false
  end

  def self.enabled?
    @ready && @ready.call.equal?(true)
  end

  def self.mount!(ready:,approved_copy:)
    return false unless approved_copy.equal?(true) && @prepared && !@ready &&
      eligible? && ready.respond_to?(:call)
    @ready=ready
    native=BluePocoPaldeaNative.singleton_class
    native.prepend(NativeArrival) unless native.ancestors.include?(NativeArrival)
    true
  end
end

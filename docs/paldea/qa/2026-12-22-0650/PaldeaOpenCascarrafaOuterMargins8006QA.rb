# frozen_string_literal: true
# Independent Android QA delta: eight existing short-grass tiles outside Cascarrafa.
module PaldeaOpenCascarrafaOuterMargins8006QA
  MAP=8006
  SIZE=[105,74].freeze
  PLAN=[[8,64],[8,66],[40,6],[40,7],[57,27],[57,28],[62,7],[62,8]].map(&:freeze).freeze
  ANCHORS=[[7,64],[8,67],[40,5],[57,26],[63,7],[62,9]].freeze
  PINS={
    "Data/blue-paldea-opening/Map8006.rxdata"=>"83cb7a3bca5583b9d604db97ed02015f68380b010c2759cdac76c4ada415c7e4",
    "Data/blue-paldea-integrated-qa/PaldeaFreeWalkCascAsadoV2QA.rb"=>"700821a2a8b89dff48bee9100822f5004cdf574cb68151c62d0339661d76b616",
    "Graphics/Pictures/PaldeaApproved8006/002.png"=>"b168161329281c1f8fab255a270335e46e13045520e5be1bb76b7b252a4a784f",
    "Graphics/Pictures/PaldeaApproved8006/003.png"=>"bdfa7acdcf093cdcbfc26c8a37f3682ff2b3649a3e57449b01af227e9d02effe",
    "Graphics/Pictures/PaldeaApproved8006/010.png"=>"428cd8e739c6a7725feace21955456c4858ca6aee55cbb182545ef1524adf484",
    "Graphics/Pictures/PaldeaApproved8006/028.png"=>"3f465aea185134197938d92d17eb6a36128639a9549252678ff7dcf609a54bba"
  }.freeze
  CLOSED=[384,0,0].freeze
  OPEN=[385,0,0].freeze
  @bound=false
  def self.cells(raw, pts)
    pts.map { |x,y| [raw.data[x,y,0],raw.data[x,y,1],raw.data[x,y,2]] }
  end
  def self.known_base?
    defined?(PaldeaFreeWalkCascarrafaAsadoQA) && PaldeaFreeWalkCascarrafaAsadoQA.clone? &&
      PaldeaFreeWalkCascarrafaAsadoQA.instance_variable_get(:@verified).is_a?(Hash) &&
      PaldeaFreeWalkCascarrafaAsadoQA.instance_variable_get(:@verified)[MAP]==true
  end
  def self.apply(id,raw,role)
    return false unless @bound && id==MAP && known_base? && raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==SIZE && raw.events.is_a?(Hash) && role &&
      (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.priorities[384]==0 && role.priorities[385]==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false if raw.events.each_value.any? { |ev| PLAN.include?([ev.x,ev.y]) }
    now=cells(raw, PLAN)
    return false unless cells(raw, ANCHORS).all? { |t| t==OPEN }
    return true if now.all? { |t| t==OPEN }
    return false unless now.all? { |t| t==CLOSED }
    changed=[]
    begin
      PLAN.each do |x,y|
        changed << [x,y]
        raw.data[x,y,0]=385
      end
    rescue StandardError,ScriptError
      changed.each { |x,y| raw.data[x,y,0]=384 }
      raise
    end
    Paldea02.note("PALDEA_CASCARRAFA_OUTER_MARGINS map=8006 tiles=#{PLAN.size}")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_CASCARRAFA_OUTER_MARGINS_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      if $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaOpenCascarrafaOuterMargins8006QA::MAP
          PaldeaOpenCascarrafaOuterMargins8006QA.apply(live.map_id,live.instance_variable_get(:@map),live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless known_base?
    return true if @bound
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each { |path,sha| PaldeaAndroidDisposableProfile.verify!(path,sha,crypto,2_000_000) }
    EventHandlers.add(:on_game_map_setup,:paldea_qa_cascarrafa_outer_margins_8006,
      proc { |id,map,role| apply(id,map,role) })
    Game.singleton_class.prepend(LoadCached)
    @bound=true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_CASCARRAFA_OUTER_MARGINS_BIND_SKIPPED",e)
    false
  end
end
PaldeaOpenCascarrafaOuterMargins8006QA.bind!

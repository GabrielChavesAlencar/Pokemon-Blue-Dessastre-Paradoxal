# frozen_string_literal: true
# Independent Android QA delta: flat east-side grass of Poco Path, after prologue.
module PaldeaOpenPocoPathEastField8028QA
  MAP=8028
  SIZE=[52,67].freeze
  PLAN=(49..59).flat_map { |y| (31..37).map { |x| [x,y].freeze } }.freeze
  ANCHORS=[[30,49],[30,54],[30,59]].freeze
  PINS={
    "Data/blue-paldea-opening/Map8028.rxdata"=>"a27fb471bd53fb6ff456e805ca0eac5362b4bf9e8d46e93d372379db3b289a52",
    "Data/blue-paldea-opening/Story.rb"=>"3ef58d2e35052f84f60412bf0049b9903c16038fcf53ef588b1ca23780e1ce95",
    "Data/blue-paldea-integrated-qa/PaldeaFreeWalkPocoPathR27QA.rb"=>"e8511ffcb2fea42b8d3a5c6ac1e9f649492614733fa2ba36655c96e84f3271af",
    "Data/blue-paldea-integrated-qa/Event8028-14.rxdata"=>"bdc78fe93de0619e5d5586a5c281731025aeaeb99922990020985dc1b009e529",
    "Data/blue-paldea-integrated-qa/Event8028-15.rxdata"=>"cf5bc290295ed66f1f619e821e1ba4501fa616df620ebf1493e43c791150e7b1",
    "Graphics/Pictures/PaldeaApproved8028/013.png"=>"a6bbd77bbedbc0ff2de7545e050b1ce15cc5728b94f270d0e3dbf066309b3cfb",
    "Graphics/Pictures/PaldeaApproved8028/014.png"=>"a2b52b66815c17c3f937e4b6d21cb02d480df5a4b83ce15f5dcf9b8c2b87481c"
  }.freeze
  CLOSED=[384,0,0].freeze
  OPEN=[385,0,0].freeze
  @bound=false
  def self.cells(raw, pts)
    pts.map { |x,y| [raw.data[x,y,0],raw.data[x,y,1],raw.data[x,y,2]] }
  end
  def self.known_base?
    defined?(PaldeaFreeWalkPocoPath8028QA) && PaldeaFreeWalkPocoPath8028QA.clone? &&
      PaldeaFreeWalkPocoPath8028QA.instance_variable_get(:@verified).is_a?(Hash) &&
      PaldeaFreeWalkPocoPath8028QA.instance_variable_get(:@verified)[MAP]==true
  end
  def self.apply(id,raw,role)
    return false unless @bound && id==MAP && known_base? && raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==SIZE && raw.events.is_a?(Hash) && role &&
      (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.priorities[384]==0 && role.priorities[385]==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false if raw.events.each_value.any? { |ev| PLAN.include?([ev.x,ev.y]) }
    now=cells(raw, PLAN)
    done=PaldeaFreeWalkPocoPath8028QA.finished?(MAP)
    if done
      return false unless cells(raw, ANCHORS).all? { |t| t==OPEN }
      return true if now.all? { |t| t==OPEN }
      return false unless now.all? { |t| t==CLOSED }
    else
      # A cached QA map may carry a complete prior delta. Only the exact
      # full 77-tile signature can be restored; refuse mixed/foreign layouts.
      return false unless now.all? { |t| t==OPEN }
    end
    changed=[]
    replacement=done ? 385 : 384
    begin
      PLAN.each do |x,y|
        changed << [x,y]
        raw.data[x,y,0]=replacement
      end
    rescue StandardError,ScriptError
      before=done ? 384 : 385
      changed.each { |x,y| raw.data[x,y,0]=before }
      raise
    end
    Paldea02.note("PALDEA_POCO_EAST_FIELD map=8028 tiles=#{PLAN.size} enabled=#{done}")
    done
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_POCO_EAST_FIELD_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      if $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaOpenPocoPathEastField8028QA::MAP
          PaldeaOpenPocoPathEastField8028QA.apply(live.map_id,live.instance_variable_get(:@map),live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_qa_poco_east_field_8028,
      proc { |id,map,role| apply(id,map,role) })
    Game.singleton_class.prepend(LoadCached)
    @bound=true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_POCO_EAST_FIELD_BIND_SKIPPED",e)
    false
  end
end
PaldeaOpenPocoPathEastField8028QA.bind!

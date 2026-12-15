# frozen_string_literal: true
# MapID source QA only. Activate after verified regional manifests and core scripts.
require "json"

module BlueMapIDLocalFly
  class Authority
    def initialize(data, regions)
      raise ArgumentError, "bad Fly manifest schema" unless data.is_a?(Hash) && data.keys.sort==%w[owners spots]
      @owner={}
      @spots={}
      raise ArgumentError, "malformed Fly manifest rows" unless data.values.all? { |v| v.is_a?(Array) && v.all? { |row| row.is_a?(Array) && row.length==2 } }
      data.fetch("owners").each do |id,region|
        raise ArgumentError, "ambiguous map owner" unless id.is_a?(Integer) && id>0 &&
          regions.key?(region) && !@owner.key?(id)
        @owner[id]=region.dup.freeze
      end
      data.fetch("spots").each do |region,point|
        raise ArgumentError,"unowned or duplicate native Fly point" unless
          valid_point?(point) && @owner[point[0]]==region && !@spots.key?(point)
        @spots[point.dup.freeze]=region.dup.freeze
      end
      @owner.freeze; @spots.freeze
    end

    def valid_point?(point)
      point.is_a?(Array) && point.length==3 && point.all? { |n| n.is_a?(Integer) && n>=0 } && point[0]>0
    end

    def owner(id); @owner[id]; end

    def clean?(region,map_id,point,visited)
      visited.respond_to?(:[]) && valid_point?(point) && @owner[map_id]==region && @owner[point[0]]==region &&
        @spots[point]==region && !!visited[point[0]]
    end
  end

  def self.context
    return nil unless @authority && $game_map && $game_temp && $PokemonGlobal
    snapshot=BlueRegions.snapshot
    return nil unless snapshot.is_a?(Hash)
    here=snapshot["current"]
    return nil unless BlueRegionData::REGISTRY.fetch("regions").key?(here) && @authority.owner($game_map.map_id)==here
    history=Marshal.dump(snapshot.fetch("travel_history",[]))
    [here,$game_map.map_id,$game_temp,history]
  end

  def self.owner(map_id); @authority&.owner(map_id); end

  def self.current_region
    current=context
    current && current[0]
  end

  def self.visible(point)
    return nil unless point.is_a?(Array)
    origin=context
    return nil unless origin && @authority.clean?(origin[0],origin[1],point,$PokemonGlobal.visitedMaps)
    point
  end

  # A map pane asks native rules for the point first. Only an actual confirmed
  # result can issue this process-local credential; nothing is written to a save.
  def self.selection(point)
    current=context
    return nil unless current && visible(point)
    @lease=[current,point.dup.freeze]
    point
  end

  def self.invalidate
    @lease=nil
  end

  def self.permitted?(point)
    origin=context
    return false unless @lease && origin && visible(point)
    prior,chosen=@lease
    prior[0]==origin[0] && prior[1]==origin[1] && prior[2].equal?(origin[2]) &&
      prior[3]==origin[3] && chosen==point
  end

  module RegionScene
    def pbGetHealingSpot(*args)
      # Native use: only Fly icons and selections. Plain atlas labels are untouched.
      point=super
      return nil unless point.is_a?(Array) && [3,4].include?(point.length)
      # ARM appends its rendering-region hint as point[3]. It must survive
      # rendering, but cannot establish ownership or become a flight lease.
      BlueMapIDLocalFly.visible(point.first(3)) ? point : nil
    end

    def pbMapScene(*args,&block)
      BlueMapIDLocalFly.invalidate
      result=super
      result ? BlueMapIDLocalFly.selection(result) : result
    end
  end

  module Field
    def pbFlyToNewLocation(pkmn=nil,move=:FLY,&block)
      return super unless move.to_s.upcase=="FLY"
      move=:FLY
      return false unless $game_temp && BlueMapIDLocalFly.permitted?($game_temp.fly_destination)
      rule=BlueRegionalPolicy.field_result(:FLY,pkmn)
      return false unless [:allowed,:native].include?(rule)
      BlueRegionalPolicy.with_field(:FLY) do
        return false unless pbCanFly?(pkmn,false)
        BlueMapIDLocalFly.invalidate
        super(pkmn,move,&block)
      end
    end
    private :pbFlyToNewLocation
  end

  module HiddenHandler
    def triggerUseMove(move,*args,&block)
      # The stock :FLY proc returns true regardless of helper outcome. Reject
      # unselected/forged/stale queued targets before that stock proc runs.
      if move.to_s.upcase=="FLY" && (!$game_temp || !BlueMapIDLocalFly.permitted?($game_temp.fly_destination))
        return false
      end
      super
    end
  end

  module SaveBoundary
    def load(*args,&block)
      BlueMapIDLocalFly.invalidate
      super
    end
    def start_new(*args,&block)
      BlueMapIDLocalFly.invalidate
      super
    end
  end

  def self.install!(path, expected_sha, crypto)
    return false if @authority
    return false unless defined?(BlueRegions) && defined?(BlueRegionalPolicy) &&
                        defined?(PokemonRegionMap_Scene) && defined?(Game) && defined?(HiddenMoveHandlers)
    return false unless File.file?(path) && !File.symlink?(path) && File.size(path)<=1_000_000
    raw=File.binread(path)
    return false unless expected_sha.match?(/\A[0-9a-f]{64}\z/) && crypto.sha256(raw)==expected_sha
    candidate=Authority.new(JSON.parse(raw),BlueRegionData::REGISTRY.fetch("regions"))
    @authority=candidate
    PokemonRegionMap_Scene.prepend(RegionScene)
    Object.prepend(Field)
    HiddenMoveHandlers.singleton_class.prepend(HiddenHandler)
    Game.singleton_class.prepend(SaveBoundary)
    true
  rescue ArgumentError, JSON::ParserError
    false
  end
end

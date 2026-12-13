# Blue MapID field policy, not a claim about original Sword/Shield rates.
# One scene-only specimen per signed grass band per actual Route 1 visit.
# Re-entering from another map refreshes the visit. No timer or extra roll.
module BlueGalarRoute1VisiblePopulation
  DIRS={2=>[0,1,8],4=>[-1,0,6],6=>[1,0,4],8=>[0,-1,2]}.transform_values(&:freeze).freeze
  def self.build(grass)
    return nil unless grass.is_a?(Array)&&grass.size==42&&grass.uniq.size==42&&
      grass.all?{|p| BlueGalarRoute1EncounterSource.point?(p) && p[0]<30 && p[1]<26}
    remaining=grass.map{|p|p.dup.freeze}.sort
    cohorts=[]
    until remaining.empty?
      queue=[remaining.shift]
      i=0
      while i<queue.size
        x,y=queue[i]
        DIRS.each_value do |dx,dy,_|
          j=remaining.index([x+dx,y+dy])
          queue << remaining.delete_at(j) if j
        end
        i+=1
      end
      cohorts << queue.sort.freeze
    end
    return nil unless cohorts.map(&:length).sort==[8,10,11,13]
    Provider.new(cohorts.freeze).method(:call).to_proc
  end

  class Provider
    def initialize(cohorts)
      @cohorts=cohorts
      @seen={}
      @visit=nil
    end

    def call(phase,step=nil,receipt=nil)
      if phase==:map_entered
        @visit=nil
        @seen.clear
        return true
      end
      return false unless eligible_native?(step)
      identity=[step[:map],step[:actor],step[:trainer],step[:meta]]
      if @visit!=identity
        @visit=identity.freeze
        @seen.clear
      end
      expected=candidate(step)
      case phase
      when :propose then expected
      when :authenticate then expected && expected==receipt
      when :placed
        return false unless expected && expected==receipt
        @seen[receipt[:component]]=true
      else false
      end
    end

    private
    def eligible_native?(step)
      step.is_a?(Hash)&&step.frozen?&&$game_map&&$game_map.map_id==7011&&
        step[:map].equal?($game_map)&&step[:actor].equal?($game_player)&&
        step[:trainer].equal?($player)&&step[:meta].equal?($PokemonGlobal)&&
        [$game_player.x,$game_player.y]==step[:to]
    end

    def candidate(s)
      x,y=s[:to]
      # Side and ahead slots come from painted, locally reachable grass.
      # Do not pop up directly on the just-vacated square.
      pairs=DIRS.filter_map do |d,(dx,dy,reverse)|
        at=[x+dx,y+dy].freeze
        next if at==s[:from]
        group=@cohorts.index{|row| row.include?(at)}
        next if !group || @seen[group]
        next unless s[:map].terrain_tag(*at)&.id==:TallGrass&&
          s[:map].passable?(x,y,d,s[:actor])&&s[:map].passable?(*at,reverse,s[:actor])&&
          s[:map].events.none?{|_,e| !e.through&&e.at_coordinate?(*at)}
        [group,d,at]
      end
      group,_,at=pairs.min_by{|g,d,xy| [d==$game_player.direction ? 0 : 1,g,d,*xy]}
      return nil unless at
      {actor_id:group+1,component:group,at:at,event_set_preserved:true}.freeze
    end
  end
  private_constant :Provider
end

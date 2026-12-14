# The first Motostoke lift stays on Map 7002. Approaching the two strata
# never opens a normal walk seam. This candidate has no production pins.
module BlueGalarMotostokeLift
  SITE=7002
  SIZE=[72,62].freeze
  KEY=:@blue_galar_motostoke_lift_v1
  PINS={}.freeze
  # cap, stand, direction toward cap, native arrival direction
  CONSOLE={
    ascent:[[55,21],[55,22],8,2].freeze,
    descent:[[55,17],[55,16],2,8].freeze
  }.freeze
  OPPOSITE={ascent: :descent,descent: :ascent}.freeze

  def self.configure!(revision:, **opts)
    raise ArgumentError,"unapproved Motostoke terrain" unless !@instance && PINS.key?(revision)
    @instance=Controller.new(PINS.fetch(revision),**opts)
  end

  def self.active
    @instance
  end

  def self.observe!
    return false if !@instance || @observed
    Scene_Map.prepend(RealTransfer)
    @observed=true
  end

  module RealTransfer
    def transfer_player(*args,&block)
      lift=BlueGalarMotostokeLift.active
      g=$game_temp
      token=lift.before(self,$map_factory,[g.player_new_map_id,g.player_new_x,g.player_new_y,g.player_new_direction]) if
         lift && g && g.player_transferring
      begin
        result=super
        lift.after(token,self,$map_factory) if token
        result
      ensure
        lift.cancel(token) if token
      end
    end
  end

  class Controller
    def initialize(sha,actions:,witness:,legitimate_starter:,visit_and_gift:)
      raise ArgumentError,"invalid Motostoke roles" unless sha.is_a?(String) && sha.match?(/\A[a-f0-9]{64}\z/) &&
        actions.is_a?(Hash) && actions.keys.sort==CONSOLE.keys.sort && actions.values.uniq.size==2 &&
        actions.values.all?{|v|v.is_a?(Integer)&&v>0} &&
        [witness,legitimate_starter,visit_and_gift].all?{|v|v.is_a?(Proc)}
      @sha,@actions=sha.dup.freeze,actions.dup.freeze
      @verify,@starter,@story=witness,legitimate_starter,visit_and_gift
    end

    def authorize!(direction,i)
      return false if @frame || !CONSOLE.key?(direction)
      @pending=nil
      c=current
      return false unless c && $scene && $map_factory && valid_map?($game_map) && exact_contact?(direction,i) &&
        $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring
      r=receipt(c)
      return false unless r && allowed?(direction,r,c)
      target=CONSOLE.fetch(OPPOSITE.fetch(direction))
      wanted=[SITE,*target[1],target[3]].freeze
      @pending={dir:direction,i:i,identity:c,state:r,scene:$scene,factory:$map_factory,
                map:$game_map,actor:$game_player,target:wanted}.freeze
      true
    end

    def before(scene,factory,target)
      p,@pending=@pending,nil
      return nil unless p && p[:target]==target && same?(p,scene,factory) &&
        exact_contact?(p[:dir],p[:i]) && allowed?(p[:dir],p[:state],p[:identity])
      token=Object.new
      @frame=[token,p]
      token
    end

    def after(token,scene,factory)
      frame=@frame
      return false unless frame && frame[0].equal?(token)
      @frame=nil
      p=frame[1]
      return false unless same?(p,scene,factory) &&
        [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==p[:target]
      r=p[:state]
      k=p[:dir]==:ascent ? :ascended : :descended
      p[:identity][0].instance_variable_set(KEY,r.merge(k=>r.fetch(k)+1).freeze)
      true
    end

    def cancel(token)
      @frame=nil if @frame && @frame[0].equal?(token)
    end

    def upper_arrived?(meta)
      owner=current
      r=owner&&owner[0].equal?(meta)&&receipt(owner)
      !!(r&&r[:ascended]>r[:descended])
    end

    private

    def current
      return nil unless $PokemonGlobal && $player && $game_player
      r=@starter.call($PokemonGlobal)
      return nil unless r.is_a?(Hash)&&r[:owner_id]==$player.id&&r[:personal_id].is_a?(Integer)
      [$PokemonGlobal,$player,r[:personal_id]].freeze
    end

    def receipt(c)
      base={schema:1,owner:c[1].id,starter:c[2],ascended:0,descended:0}.freeze
      return base unless c[0].instance_variable_defined?(KEY)
      r=c[0].instance_variable_get(KEY)
      return nil unless r.is_a?(Hash) && r.keys.sort==base.keys.sort &&
        r.values_at(:schema,:owner,:starter)==base.values_at(:schema,:owner,:starter) &&
        [:ascended,:descended].all?{|k|r[k].is_a?(Integer)&&r[k].between?(0,65535)} &&
        [0,1].include?(r[:ascended]-r[:descended])
      r
    end

    def allowed?(d,r,c)
      d==:ascent ? (r[:ascended]==r[:descended] && r[:ascended]<65535 &&
        (r[:ascended]>0 || @story.call(c[0])==true)) : r[:ascended]>r[:descended]
    end

    def valid_map?(m)
      m && m.map_id==SITE && [m.width,m.height]==SIZE && @verify.call(m,@sha)==true
    end

    def exact_contact?(d,i)
      cap,stand,face,_=CONSOLE.fetch(d)
      return false unless $game_system && i && i.equal?($game_system.map_interpreter) && i.running? &&
        [$game_player.x,$game_player.y,$game_player.direction]==[*stand,face]
      e=$game_map.events[@actions.fetch(d)]
      e && e.name=="GALAR_MOTOSTOKE_LIFT_#{d.to_s.upcase}" && [e.x,e.y]==cap && e.map_id==SITE &&
        e.trigger==0 && e.equal?(i.get_self) && e.list.equal?(i.instance_variable_get(:@list))
    end

    def same?(p,scene,factory)
      c=current
      c && c[0].equal?(p[:identity][0]) && c[1].equal?(p[:identity][1]) && c[2]==p[:identity][2] &&
        receipt(c)==p[:state] && scene.equal?(p[:scene]) && scene.equal?($scene) &&
        factory.equal?(p[:factory]) && factory.equal?($map_factory) &&
        $game_map.equal?(p[:map]) && valid_map?($game_map) && $game_player.equal?(p[:actor])
    end
  end
  private_constant :Controller
end

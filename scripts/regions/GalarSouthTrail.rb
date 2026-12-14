# Isolated first-visit southern route. Without signed pages, actual rail
# receipt, and standalone Meetup Sonia authorization it never opens a portal.
module BlueGalarSouthTrail
  PINS={}.freeze
  STORE=:@blue_galar_south_trail_v1
  PAIRS={
    meetup_to_rolling:[7038,7039,7331,1,:rolling_to_meetup],
    rolling_to_meetup:[7039,7038,7332,0,:meetup_to_rolling],
    rolling_to_east:[7039,7042,7333,2,:east_to_rolling],
    east_to_rolling:[7042,7039,7334,1,:rolling_to_east],
    east_to_motostoke:[7042,7002,7335,3,:motostoke_to_east],
    motostoke_to_east:[7002,7042,7336,2,:east_to_motostoke]
  }.transform_values(&:freeze).freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze
  OPP={2=>8,4=>6,6=>4,8=>2}.freeze

  def self.prepare(revision:,seats:,verify_map:,read_starter:,rail_arrived:,meetup_ready:,isolated:)
    return nil if @active||!PINS.key?(revision)||
      !revision.is_a?(String)||!revision.match?(/\A[0-9a-f]{64}\z/)||
      !seats.is_a?(Hash)||seats.keys.sort!=PAIRS.keys.sort||
      ![verify_map,read_starter,rail_arrived,meetup_ready,isolated].all?{|v|v.is_a?(Proc)}||isolated.call!=true
    rows=seats.to_h do |key,row|
      mid,dst,id,_depth,back=PAIRS.fetch(key)
      return nil unless row.is_a?(Hash)&&row.keys.sort==[:map,:id,:reverse,:stand,:action,:face,:destination,:sha256].sort&&
        row.values_at(:map,:id,:reverse)==[mid,id,back]&&
        [:stand,:action].all?{|k|row[k].is_a?(Array)&&row[k].size==2&&row[k].all?{|v|v.is_a?(Integer)&&v>=0}}&&
        row[:destination].is_a?(Array)&&row[:destination].size==4&&row[:destination][0]==dst&&
        DIR.key?(row[:face])&&row[:stand].zip(DIR[row[:face]]).map{|x,y|x+y}==row[:action]&&
        row[:sha256].is_a?(String)&&row[:sha256].match?(/\A[0-9a-f]{64}\z/)
      [key,row.to_h{|k,v|[k,v.is_a?(Array)||v.is_a?(String) ? v.dup.freeze : v]}.freeze]
    end
    return nil unless rows.all?{|key,r|b=rows.fetch(PAIRS[key].last); r[:destination]==[b[:map],*b[:stand],OPP[b[:face]]]}
    signed=rows.sort.map do |key,r|
      [key,r[:map],r[:id],r[:reverse],*r[:stand],*r[:action],r[:face],*r[:destination],r[:sha256]].join(",")
    end
    return nil unless defined?(BlueGalarRailEngineEnvelope)&&
      BlueGalarRailEngineEnvelope.sha256("galar:south-land:v1\n"+signed.join("\n"))==PINS[revision]
    Gate.new(revision,rows.freeze,verify_map,read_starter,rail_arrived,meetup_ready,isolated)
  end
  def self.active;@active;end
  def self.publish!(gate)
    return false if @active||!gate.is_a?(Gate)||gate.bind! != true||
      (!BlueGalarNativeActionTransit.installed?&&BlueGalarNativeActionTransit.install! != true)
    @active=gate
    true
  end

  class Gate
    def initialize(revision,rows,maps,starter,rail,meetup,isolated)
      @revision,@rows,@maps,@starter,@rail,@meetup,@isolated=revision,rows,maps,starter,rail,meetup,isolated
    end
    def bind!
      BlueGalarNativeActionTransit.configure!(scope: :south_land,cohort:@revision,
        verify:method(:verify).to_proc,accepted:method(:accept).to_proc)
    end
    def reached_city?(meta)
      who=identity
      who&&who[0].equal?(meta)&&progress(who)==3
    end
    def authorize!(key,i)
      row=@rows[key]
      who=row&&identity
      return false unless who&&contact(key,i)
      depth=progress(who)
      return false unless depth&&permitted(key,depth,who)
      target=row[:destination]
      ticket={key:key,source:$game_map,target:target,identity:who,interpreter:i,depth:depth}.freeze
      BlueGalarNativeActionTransit.arm(:south_land,ticket)
    end

    private
    def identity
      return nil unless @isolated.call==true&&$PokemonGlobal&&$player&&
        defined?(BlueRegions)&&BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
      who=@starter.call($PokemonGlobal)
      return nil unless who.is_a?(Hash)&&who[:owner_id]==$player.id&&
        who[:personal_id].is_a?(Integer)&&@rail.call($PokemonGlobal)==true
      [$PokemonGlobal,$player,who[:owner_id],who[:personal_id]].freeze
    end
    def progress(who)
      return 0 unless who[0].instance_variable_defined?(STORE)
      a=who[0].instance_variable_get(STORE)
      return nil unless a.is_a?(Array)&&a.size==4&&a[0,3]==[1,who[2],who[3]]&&a[3].is_a?(Integer)&&a[3].between?(1,3)
      a[3]
    end
    def permitted(key,depth,who)
      case key
      when :meetup_to_rolling then depth>=1||@meetup.call(who[0])==true
      when :rolling_to_east,:rolling_to_meetup then depth>=1
      when :east_to_motostoke,:east_to_rolling then depth>=2
      when :motostoke_to_east then depth==3
      else false
      end
    end
    def contact(k,i)
      r=@rows.fetch(k)
      m=$game_map
      e=i&&i.get_self
      m&&m.map_id==r[:map]&&@maps.call(m,r[:map],r[:sha256])==true&&$game_player&&
        e&&e.map_id==r[:map]&&e.id==r[:id]&&m.events[e.id].equal?(e)&&
        e.name=="GALAR_SOUTH_LAND_"+k.to_s.upcase&&e.trigger==0&&
        [e.x,e.y]==r[:action]&&e.list.equal?(i.instance_variable_get(:@list))&&
        [$game_player.x,$game_player.y,$game_player.direction]==[*r[:stand],r[:face]]
    end
    def verify(step,ticket,who)
      k=ticket[:key]
      return false unless identity==who&&who.equal?(ticket[:identity])&&
        progress(who)==ticket[:depth]&&permitted(k,ticket[:depth],who)
      case step
      when :arm,:depart then contact(k,ticket[:interpreter])==true
      when :arrival
        row=@rows.fetch(PAIRS[k].last)
        @maps.call($game_map,row[:map],row[:sha256])==true
      else false
      end
    end
    def accept(cue)
      ticket=cue[:ticket]
      who=cue[:owner]
      return false unless cue[:scope]==:south_land&&cue[:cohort]==@revision&&ticket.is_a?(Hash)&&who&&
        cue[:native_map].equal?($game_map)&&cue[:at]==ticket[:target]&&verify(:arrival,ticket,who)
      rank=PAIRS.fetch(ticket[:key])[3]
      who[0].instance_variable_set(STORE,[1,who[2],who[3],rank].freeze) if rank>ticket[:depth]
      true
    end
  end
  private_constant :Gate
end

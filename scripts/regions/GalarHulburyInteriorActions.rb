# Guarded native Action adapter. No compiled room or item may activate merely on load.
module BlueGalarHulburyInteriorActions
  PINS={}.freeze
  KEYS={
    lobby:[:welcome,:sign_in],
    mission:[:red_1,:yellow_1,:red_2,:yellow_2,:red_3,:blue_1,:blue_2],
    arena:[:nessa],
    captains_table:[:sonia_lunch]
  }.transform_values(&:freeze).freeze
  def self.prepare(revision:,room_ids:,seats:,owner:,map_attest:,isolated:,dialogue:,
                   stadium:,valve:,battle:,story_allowed:,record_lunch:,reward:)
    return nil if @active||!revision.is_a?(String)||!PINS.key?(revision)||
      !room_ids.is_a?(Hash)||room_ids.keys.sort!=KEYS.keys.sort||room_ids.values.uniq.size!=4||
      !room_ids.values.all?{|n|n.is_a?(Integer)&&n.between?(7100,7999)}||
      !seats.is_a?(Hash)||seats.keys.sort!=KEYS.keys.sort||
      ![owner,map_attest,isolated,dialogue,stadium,valve,battle,story_allowed,record_lunch,reward].all?{|p|p.is_a?(Proc)}
    rows=seats.to_h do |role,actors|
      return nil unless actors.is_a?(Hash)&&actors.keys.sort==KEYS.fetch(role).sort
      checked=actors.to_h do |key,row|
        return nil unless row.is_a?(Hash)&&row.keys.sort==[:event,:face,:name,:stand,:tile]&&
          row[:event].is_a?(Integer)&&row[:event]>0&&row[:name]=="GALAR_HULBURY_#{role.to_s.upcase}_#{key.to_s.upcase}"&&
          [row[:stand],row[:tile]].all?{|p|p.is_a?(Array)&&p.size==2&&p.all?{|i|i.is_a?(Integer)&&i>=0}}&&
          {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}[row[:face]]==row[:tile].zip(row[:stand]).map{|x,y|x-y}
        [key,{event:row[:event],face:row[:face],name:row[:name].dup.freeze,
          stand:row[:stand].dup.freeze,tile:row[:tile].dup.freeze}.freeze]
      end.freeze
      return nil unless checked.values.map{|r|r[:event]}.uniq.size==checked.size
      [role,checked]
    end.freeze
    signing=rows.sort.flat_map do |role,actors|
      actors.sort.map{|key,row|[role,room_ids.fetch(role),key,row[:event],*row[:tile],*row[:stand],row[:face],row[:name]].join(",")}
    end
    return nil unless BlueGalarRailEngineEnvelope.sha256((["galar:hulbury:interior:v1"]+signing).join("\n"))==PINS[revision]
    Controller.new(revision.dup.freeze,room_ids.dup.freeze,rows,owner,map_attest,isolated,dialogue,
      stadium,valve,battle,story_allowed,record_lunch,reward)
  end
  def self.publish!(driver)
    return false if @active||!driver.is_a?(Controller)||!driver.ready?
    @active=driver
    true
  end
  def self.interact!(role,key,i);@active ? @active.interact!(role,key,i) : :closed;end
  class Controller
    def initialize(rev,ids,rows,owner,attest,isolated,dialogue,stadium,valve,battle,story,lunch,reward)
      @revision,@ids,@rows,@owner,@attest,@isolated=rev,ids,rows,owner,attest,isolated
      @dialogue,@stadium,@valve,@battle,@story,@lunch,@reward=dialogue,stadium,valve,battle,story,lunch,reward
    end
    def ready?;@isolated.call==true;end
    def verified_lunch?(proof,id)
      pending=@lunch_witness
      pending&&pending[0].equal?(proof)&&pending[1]==id&&current==id&&physical?(:captains_table,:sonia_lunch,pending[2])
    end
    def verified_gift?(proof,id)
      pending=@gift_witness
      pending&&pending[0].equal?(proof)&&pending[1]==id&&current==id&&physical?(:captains_table,:sonia_lunch,pending[2])
    end
    def interact!(role,key,i)
      return :closed if @busy||!@rows.key?(role)||!@rows[role].key?(key)
      id=current
      return :closed unless id&&physical?(role,key,i)
      @busy=true
      begin
        case role
        when :lobby
          return :closed unless @stadium.call(:lobby,id)==true
          @dialogue.call(key,i,id)==true&&current==id&&physical?(role,key,i) ? :spoke : :closed
        when :mission
          return :closed unless @stadium.call(:mission,id)==true
          @valve.call(key,i,id,@rows[role].fetch(key))==true ? :turned : :closed
        when :arena
          return :closed unless @stadium.call(:arena,id)==true
          @battle.call(:nessa,i,id,@rows[role].fetch(key))
        when :captains_table
          return :closed unless @story.call(:captains_table)==true
          outside=-> {current!=id||!physical?(role,key,i)}
          unless @story.call(:retaliate_reward)==true
            return :closed unless @dialogue.call(:rose_and_sonia_lunch,i,id)==true&&!outside.call
            p={map:@ids.fetch(role),role:role,owner:id[2],starter:id[3],completed:true}.freeze
            @lunch_witness=[p,id,i].freeze
            return :closed unless @lunch.call(p)==true&&!outside.call
          end
          return :closed unless @story.call(:retaliate_reward)==true&&!outside.call
          prize={map:@ids.fetch(role),role:role,owner:id[2],starter:id[3]}.freeze
          @gift_witness=[prize,id,i].freeze
          @reward.call(prize)
        end
      ensure
        @busy=false
        @lunch_witness=@gift_witness=nil
      end
    end
    private
    def current
      z=@owner.call
      return nil unless ready?&&z.is_a?(Array)&&z.size==4&&z[0]&&z[1]&&
        z[0].equal?($PokemonGlobal)&&z[1].equal?($player)&&$player.id==z[2]&&z[3].is_a?(Integer)
      z.dup.freeze
    end
    def physical?(role,key,i)
      r=@rows.fetch(role).fetch(key);id=@ids[role]
      return false unless $game_map&&$game_map.map_id==id&&$game_system&&$game_player&&$game_temp&&
        !$game_temp.in_battle&&!$game_temp.player_transferring&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&
        [$game_player.x,$game_player.y,$game_player.direction]==[*r[:stand],r[:face]]&&
        @attest.call($game_map,role,@revision)==true
      e=$game_map.events[r[:event]]
      e&&e.equal?(i.get_self)&&e.id==r[:event]&&e.map_id==id&&e.trigger==0&&
        e.name==r[:name]&&[e.x,e.y]==r[:tile]&&e.list.equal?(i.instance_variable_get(:@list))
    end
  end
  private_constant :Controller
end

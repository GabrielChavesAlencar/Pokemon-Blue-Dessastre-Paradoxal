# Staged Circhester trap-course adapter for the approved 2D maps.
# No input patch, teleport, or counter write is installed by requiring this file.
module BlueGalarCirchesterTrapCourse
  BOARDS={
    sword:"4f8f64e43aa54c9195fb4a7cceb84472d00936cbf891c6dcf3e77571366394df",
    shield:"38118def5e90d1d5e7a7c5da46bd1e94597b7bb4baac2e3dd011804b3af9c6af"
  }.freeze
  PITS=[[13,9],[22,10],[26,10],[18,11],[10,12],[14,13],[26,13],[8,14],[19,14],
        [17,19],[12,22],[18,23],[7,25],[15,25],[23,25],
        [11,31],[7,32],[23,32],[18,34],[9,35],[25,35]].map(&:freeze).freeze
  START=[17,38].freeze
  CHECKS=[[9,27],[24,16],[17,5]].map(&:freeze).freeze
  OFFSETS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze

  def self.prepare(edition:,art:,owner:,armed:,verify:,floor:,reset:,complete:)
    return nil unless BOARDS[edition]&&BOARDS[edition]==art&&
      [owner,armed,verify,floor,reset,complete].all?{|f|f.is_a?(Proc)}
    Course.new(edition,owner,armed,verify,floor,reset,complete)
  end

  class Course
    def initialize(edition,owner,armed,verify,floor,reset,complete)
      @edition,@owner,@armed,@verify,@floor,@reset,@complete=edition,owner,armed,verify,floor,reset,complete
    end
    def enter!(mark)
      now=@owner.call
      return false if @busy||@run||!who?(now)||@armed.call!=true||!mark.is_a?(Hash)||
        mark[:at]!=START||@floor.call(START)!=true||
        !attested?(:enter,mark,now)
      @run={owner:now.dup.freeze,at:START,checkpoint:0,last_frame:mark[:frame]}.freeze
      true
    end
    def detector(mark)
      run=@run
      return nil unless active?(run)&&mark.is_a?(Hash)&&mark[:at]==run[:at]&&attested?(:detector,mark,run[:owner])
      here=run[:at]
      near=PITS.map{|xy| (here[0]-xy[0]).abs+(here[1]-xy[1]).abs}.min
      near<=1 ? :near : (near<=3 ? :weak : :none)
    end
    def step!(mark)
      run=@run
      return :blocked unless active?(run)&&mark.is_a?(Hash)&&mark[:from]==run[:at]&&
        mark[:frame].is_a?(Integer)&&mark[:frame]>run[:last_frame]&&
        (off=OFFSETS[mark[:direction]])
      target=[run[:at][0]+off[0],run[:at][1]+off[1]].freeze
      return :blocked unless mark[:at]==target&&@floor.call(target)==true&&attested?(:step,mark,run[:owner])
      @busy=true
      begin
        if PITS.include?(target)
          back=run[:checkpoint].zero? ? START : CHECKS.fetch(run[:checkpoint]-1)
          landed=@reset.call(target,back,mark)
          unless landed.is_a?(Hash)&&landed[:from]==target&&landed[:at]==back&&
              landed[:frame].is_a?(Integer)&&landed[:frame]>=mark[:frame]&&
              armed_for?(run[:owner])&&attested?(:reset,landed,run[:owner])
            @run=nil
            return :restart_required
          end
          @run=run.merge(at:back,last_frame:landed[:frame]).freeze
          return :fell
        end
        i=run[:checkpoint]
        due=case target[1]
            when 27 then 0 if target[0].between?(7,10)
            when 16 then 1 if target[0].between?(23,26)
            when 5 then 2 if target==CHECKS.last
            end
        if due&&due>i
          @run=nil
          return :restart_required
        end
        i+=1 if due==i
        @run=run.merge(at:target,checkpoint:i,last_frame:mark[:frame]).freeze
        i==CHECKS.length ? :ready : :walk
      ensure
        @busy=false
      end
    end
    def finish!(mark)
      run=@run
      return false unless active?(run)&&run[:checkpoint]==CHECKS.length&&run[:at]==CHECKS.last&&
        mark.is_a?(Hash)&&mark[:at]==run[:at]&&attested?(:finish,mark,run[:owner])
      @busy=true
      begin
        ok=@complete.call({owner:run[:owner][2],starter:run[:owner][3],venue:7008,
            native_trap_room_variant:@edition,real_courses:[1,2,3].freeze,proof:mark}.freeze)
        still=armed_for?(run[:owner])
        @run=nil if !still||ok==true
        still&&ok==true
      ensure
        @busy=false
      end
    end
    def leave!
      return false if @busy
      @run=nil
      true
    end
    private
    def who?(a)
      a.is_a?(Array)&&a.size==4&&a[0]&&a[1]&&a[0].equal?($PokemonGlobal)&&a[1].equal?($player)&&
        a[2]==$player.id&&a[3].is_a?(Integer)
    end
    def armed_for?(a)
      now=@owner.call
      @armed.call==true&&who?(now)&&a[0].equal?(now[0])&&a[1].equal?(now[1])&&a[2,2]==now[2,2]
    end
    def active?(r);!@busy&&r&&armed_for?(r[:owner]);end
    def attested?(kind,m,o)
      m[:frame].is_a?(Integer)&&m[:frame]>=0&&m.values_at(:owner,:starter)==o[2,2]&&
        @verify.call(kind,m,o)==true&&armed_for?(o)
    end
  end
  private_constant :Course
end

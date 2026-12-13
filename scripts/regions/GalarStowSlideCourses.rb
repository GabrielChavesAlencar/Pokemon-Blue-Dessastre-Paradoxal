# Movement routes adapted from the approved Sword/Shield Stow boards.
# No vanilla sliding, global input interception, or stock coordinates are changed.
module BlueGalarStowSlideCourses
  WIDTH=30
  HEIGHT=42
  BOARD={
    sword:"02076d6ca2da5050a7e57d6329186645ba4d5549",
    shield:"25624ac69e982f5507b85e2be6886392d46d5050"
  }.freeze
  TRAINERS={sword:[:ian,:claire,:simon],shield:[:clive,:lynne,:roy]}.transform_values(&:freeze).freeze
  SPINE=[
    [[15,4],[12,4],[12,7],[20,7],[20,10],[10,10],[10,13],[14,13],[14,15]],
    [[14,16],[14,18],[7,18],[7,21],[21,21],[21,24],[12,24],[12,27]],
    [[12,28],[12,30],[23,30],[23,32],[7,32],[7,36],[17,36],[17,39]]
  ].map{|leg|leg.map(&:freeze).freeze}.freeze
  STEP={[0,1]=>2,[-1,0]=>4,[1,0]=>6,[0,-1]=>8}.freeze

  def self.build(edition:,art:,verify:,move:)
    return nil unless BOARD.fetch(edition,nil)==art && art &&
      verify.is_a?(Proc) && move.is_a?(Proc)
    Course.new(edition,verify,move)
  end

  def self.cells(index)
    return nil unless index.is_a?(Integer) && index.between?(1,3)
    points=SPINE.fetch(index-1)
    out=[points.first]
    points.each_cons(2) do |a,b|
      dx=b[0]<=>a[0]
      dy=b[1]<=>a[1]
      raise "Stow candidate is not cardinal" if (dx==0)==(dy==0)
      p=a
      until p==b
        p=[p[0]+dx,p[1]+dy].freeze
        raise "Stow candidate crosses a wall or loops" unless
          p[0].between?(1,WIDTH-2) && p[1].between?(1,HEIGHT-2) && !out.include?(p)
        out<<p
      end
    end
    out.freeze
  end

  class Course
    def initialize(edition,verify,move)
      @edition,@verify,@move=edition,verify,move
      @live=nil
    end
    def start(index,receipt)
      path=BlueGalarStowSlideCourses.cells(index)
      return false if @live || !path || !receipt.is_a?(Hash) ||
        receipt[:at]!=path.first || @verify.call(:start,index,receipt)!=true
      @live={index:index,path:path,offset:0,owner:receipt[:owner]}.freeze
      true
    end
    def steer(direction,receipt)
      run=@live
      return false unless run && receipt.is_a?(Hash) && receipt[:owner]==run[:owner]
      i=run[:offset]
      a,b=run[:path][i,2]
      return false unless a && b && receipt[:at]==a &&
        STEP[[b[0]-a[0],b[1]-a[1]]]==direction && @verify.call(:steer,run[:index],receipt)==true
      # Adapter invokes exactly one mounted movement callback and observes
      # the real registered player at the next adjacent tile.
      witness=@move.call(a,b,direction,receipt)
      return false unless @live.equal?(run) && witness.is_a?(Hash) &&
        witness[:from]==a && witness[:at]==b && witness[:owner]==run[:owner] &&
        @verify.call(:arrived,run[:index],witness)==true
      @live=run.merge(offset:i+1).freeze
      true
    end
    def at_trainer?(receipt)
      run=@live
      run && run[:offset]==run[:path].length-1 && receipt.is_a?(Hash) && receipt[:owner]==run[:owner] &&
        receipt[:at]==run[:path].last && receipt[:trainer]==TRAINERS.fetch(@edition).fetch(run[:index]-1) &&
        @verify.call(:contact_trainer,run[:index],receipt)==true
    end
    def finish(receipt)
      return false unless at_trainer?(receipt) && @verify.call(:prior_or_new_victory,@live[:index],receipt)==true
      @live=nil
      true
    end
    def abort(receipt)
      return false unless @live && receipt.is_a?(Hash)&&receipt[:owner]==@live[:owner]&&
        @verify.call(:abort,@live[:index],receipt)==true
      @live=nil
      true
    end
  end
  private_constant :Course
end

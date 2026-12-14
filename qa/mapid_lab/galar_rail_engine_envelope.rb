# Standard-library-free primitives for an isolated embedded RGSS runner.
# Digest is the exact implementation already exercised in native G01Y.
module BlueGalarRailEngineEnvelope
  extend self
  MASK=0xffffffff
  K=%w[428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5
    d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174
    e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da
    983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967
    27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85
    a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070
    19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3
    748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2].map{|x|x.to_i(16)}.freeze
  INITIAL=%w[6a09e667 bb67ae85 3c6ef372 a54ff53a 510e527f 9b05688c 1f83d9ab 5be0cd19].map{|x|x.to_i(16)}.freeze

  def rotate(x,n); ((x>>n)|(x<<(32-n)))&MASK; end
  def sha256(raw)
    data=raw.b+"\x80".b
    data<<"\x00".b*((56-data.bytesize%64)%64)
    length=raw.bytesize*8
    data<<[length>>32,length&MASK].pack("N2")
    acc=INITIAL.dup
    data.unpack("N*").each_slice(16) do |buf|
      16.upto(63) do |i|
        x,y=buf[i-15],buf[i-2]
        p=rotate(x,7)^rotate(x,18)^(x>>3)
        q=rotate(y,17)^rotate(y,19)^(y>>10)
        buf[i]=(buf[i-16]+p+buf[i-7]+q)&MASK
      end
      a,b,c,d,e,f,g,h=*acc
      64.times do |i|
        s=rotate(e,6)^rotate(e,11)^rotate(e,25)
        t=(h+s+((e&f)^((~e)&g))+K[i]+buf[i])&MASK
        u=rotate(a,2)^rotate(a,13)^rotate(a,22)
        h,g,f,e,d,c,b,a=g,f,e,(d+t)&MASK,c,b,a,(t+u+((a&b)^(a&c)^(b&c)))&MASK
      end
      acc=acc.zip([a,b,c,d,e,f,g,h]).map{|x,y|(x+y)&MASK}
    end
    acc.map{|x|"%08x"%x}.join
  end

  def parse(raw)
    raise ArgumentError,"bad JSON input" unless raw.is_a?(String)&&raw.bytesize.between?(1,256*1024)
    Parser.new(raw.b).read
  end

  # Exactly the ordered JSON formatting used by the existing proof helpers.
  # Values in those receipts are bounded primitives, not arbitrary objects.
  def generate(o,depth=0)
    raise ArgumentError,"unsupported receipt value" if depth>24
    case o
    when String
      s=o.dup.force_encoding(Encoding::UTF_8)
      raise ArgumentError,"invalid receipt string" unless s.valid_encoding?
      encoded=s.codepoints.map do |q|
        case q
        when 34,92 then "\\"+[q].pack("U")
        when 8 then "\\b"
        when 9 then "\\t"
        when 10 then "\\n"
        when 12 then "\\f"
        when 13 then "\\r"
        when 0..31 then "\\u%04x"%q
        else [q].pack("U")
        end
      end.join
      '"'+encoded+'"'
    when Integer then o.to_s
    when NilClass then "null"
    when TrueClass then "true"
    when FalseClass then "false"
    when Array then "["+o.map{|i|generate(i,depth+1)}.join(",")+"]"
    when Hash
      raise ArgumentError,"invalid receipt key" unless o.keys.all?{|k|k.is_a?(String)}
      "{"+o.map{|k,v|generate(k,depth+1)+":"+generate(v,depth+1)}.join(",")+"}"
    else raise ArgumentError,"unsupported receipt value"
    end
  end

  def file_sha256(path)
    raise ArgumentError,"invalid candidate image" unless path.is_a?(String)&&File.file?(path)&&!File.symlink?(path)
    raw=File.binread(path,16*1024*1024+1)
    raise ArgumentError,"invalid candidate image size" unless raw.bytesize.between?(1,16*1024*1024)
    sha256(raw)
  end

  class Parser
    def initialize(bytes)
      @s=bytes; @pos=0
    end
    def read
      ws
      r=value(0)
      ws
      fail_parse unless @pos==@s.bytesize
      r
    end

    private
    def fail_parse
      raise ArgumentError,"invalid signed JSON at byte #{@pos}"
    end
    def byte;@s.getbyte(@pos);end
    def ws
      @pos+=1 while [9,10,13,32].include?(byte)
    end
    def take(b)
      return false unless byte==b
      @pos+=1
      true
    end
    def require_byte(b);fail_parse unless take(b);end
    def literal(t,v)
      fail_parse unless @s.byteslice(@pos,t.bytesize)==t
      @pos+=t.bytesize
      v
    end
    def value(depth)
      fail_parse if depth>24
      ws
      case byte
      when 123
        @pos+=1
        h={}
        ws
        return h if take(125)
        loop do
          k=string
          fail_parse if h.key?(k)
          ws;require_byte(58)
          h[k]=value(depth+1)
          ws
          break if take(125)
          require_byte(44);ws
        end
        h
      when 91
        @pos+=1
        a=[]
        ws
        return a if take(93)
        loop do
          a<<value(depth+1)
          ws
          break if take(93)
          require_byte(44)
        end
        a
      when 34 then string
      when 116 then literal("true",true)
      when 102 then literal("false",false)
      when 110 then literal("null",nil)
      when 45,48..57 then integer
      else fail_parse
      end
    end
    def integer
      start=@pos
      @pos+=1 if byte==45
      if take(48)
        fail_parse if byte&&byte.between?(48,57)
      else
        fail_parse unless byte&&byte.between?(49,57)
        @pos+=1 while byte&&byte.between?(48,57)
      end
      fail_parse if @pos-start>20
      Integer(@s.byteslice(start,@pos-start),10)
    end
    def hex4
      s=@s.byteslice(@pos,4)
      fail_parse unless s&&s.match?(/\A[0-9a-fA-F]{4}\z/)
      @pos+=4
      s.to_i(16)
    end
    def string
      require_byte(34)
      out="".b
      loop do
        b=byte
        fail_parse unless b&&b>=32
        @pos+=1
        break if b==34
        if b!=92
          out<<b
          next
        end
        esc=byte
        @pos+=1
        case esc
        when 34,47,92 then out<<esc
        when 98 then out<<8
        when 102 then out<<12
        when 110 then out<<10
        when 114 then out<<13
        when 116 then out<<9
        when 117
          cp=hex4
          if cp.between?(0xd800,0xdbff)
            require_byte(92);require_byte(117)
            tail=hex4
            fail_parse unless tail.between?(0xdc00,0xdfff)
            cp=0x10000+((cp-0xd800)<<10)+(tail-0xdc00)
          elsif cp.between?(0xdc00,0xdfff)
            fail_parse
          end
          out<<[cp].pack("U").b
        else fail_parse
        end
      end
      out.force_encoding(Encoding::UTF_8)
      fail_parse unless out.valid_encoding?
      out
    end
  end
  private_constant :Parser
end

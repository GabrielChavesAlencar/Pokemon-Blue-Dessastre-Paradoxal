# frozen_string_literal: true
# Private, primitive-only helpers for embedded Ruby without json/digest/date.
module BluePaldeaTeraRaid
  module Portable
    module_function
    # JSON round-trip semantics for supported primitive types, without parsing source text.
    def copy(value)
      case value
      when Hash
        result={}
        value.each { |k,v| result[k.is_a?(String) ? k.dup : k.to_s]=copy(v) }
        result
      when Array then value.map { |v| copy(v) }
      when String then value.dup
      when Symbol then value.to_s
      when Integer, Float, TrueClass, FalseClass, NilClass then value
      else raise ArgumentError,"non-primitive value #{value.class}"
      end
    end
    def freeze_tree(value)
      case value
      when Hash then value.each { |k,v| freeze_tree(k);freeze_tree(v) }
      when Array then value.each { |v| freeze_tree(v) }
      end
      value.freeze
    end
    # Deterministic JSON.stringify-compatible compact serialization for seed/receipt
    # arrays. No global JSON constant or monkey patch. Preserve UTF-8 bytes.
    def json_string(s)
      raise ArgumentError,'invalid string encoding' unless s.valid_encoding?
      body=s.each_codepoint.map do |c|
        case c
        when 34 then '\\"'
        when 92 then '\\\\'
        when 8 then '\\b'
        when 12 then '\\f'
        when 10 then '\\n'
        when 13 then '\\r'
        when 9 then '\\t'
        when 0..31 then sprintf('\\u%04x',c)
        else c.chr(Encoding::UTF_8)
        end
      end.join
      '"' + body + '"'
    end
    def json(value)
      case value
      when Hash then '{'+value.map { |k,v| json_string(k.to_s)+':'+json(v) }.join(',')+'}'
      when Array then '['+value.map { |v| json(v) }.join(',')+']'
      when String then json_string(value)
      when Symbol then json_string(value.to_s)
      when Integer then value.to_s
      when Float
        raise ArgumentError,'nonfinite JSON float' unless value.finite?
        value.to_s
      when true then 'true'
      when false then 'false'
      when nil then 'null'
      else raise ArgumentError,"non-primitive value #{value.class}"
      end
    end
    K=[
      0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
      0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
      0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
      0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
      0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
      0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
      0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
      0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
    ].freeze
    INITIAL=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19].freeze
    MASK32=0xffffffff
    def rotr(x,n); ((x>>n)|(x<<(32-n)))&MASK32; end
    def sha256(raw)
      data=raw.b
      length=data.bytesize*8
      # binary string padding, 64-bit big-endian length
      data=data + [128].pack('C') + ("\x00".b * ((55-data.bytesize)%64)) + [length>>32,length&MASK32].pack('N2')
      state=INITIAL.dup
      offset=0
      while offset<data.bytesize
        w=data.byteslice(offset,64).unpack('N16')
        16.upto(63) do |i|
          a=w[i-15]; b=w[i-2]
          small0=rotr(a,7)^rotr(a,18)^(a>>3)
          small1=rotr(b,17)^rotr(b,19)^(b>>10)
          w[i]=(w[i-16]+small0+w[i-7]+small1)&MASK32
        end
        a,b,c,d,e,f,g,h=state
        64.times do |i|
          big1=rotr(e,6)^rotr(e,11)^rotr(e,25)
          choose=(e&f)^((~e)&g)
          t1=(h+big1+choose+K[i]+w[i])&MASK32
          big0=rotr(a,2)^rotr(a,13)^rotr(a,22)
          majority=(a&b)^(a&c)^(b&c)
          t2=(big0+majority)&MASK32
          a,b,c,d,e,f,g,h=(t1+t2)&MASK32,a,b,c,(d+t1)&MASK32,e,f,g
        end
        state=state.zip([a,b,c,d,e,f,g,h]).map { |x,y| (x+y)&MASK32 }
        offset+=64
      end
      state.pack('N8')
    end
    def sha256_hex(raw); sha256(raw).unpack1('H*'); end

    # Ruby Date's default Italy reform semantics (for modern dates, Gregorian).
    # Day is immutable and can compare by Julian day. No clock or TZ reads.
    class Day
      include Comparable
      attr_reader :jd
      def self.leap(year,greg)
        greg ? (year%4==0 && (year%100!=0 || year%400==0)) : year%4==0
      end
      def self.parse(str)
        raise ArgumentError,'day must be YYYY-MM-DD' unless str.is_a?(String) && str.match?(/\A\d{4}-\d{2}-\d{2}\z/)
        y,m,d=str.split('-').map(&:to_i)
        raise ArgumentError,'invalid calendar month' unless m.between?(1,12)
        reform_gap=y==1582 && m==10 && d.between?(5,14)
        greg=( [y,m,d] <=> [1582,10,15] )>=0
        days=[31,leap(y,greg) ? 29 : 28,31,30,31,30,31,31,30,31,30,31]
        raise ArgumentError,'invalid calendar day' unless d.between?(1,days[m-1]) && !reform_gap
        a=(14-m)/12;yy=y+4800-a;mm=m+12*a-3
        jd=d+(153*mm+2)/5+365*yy+yy/4
        jd+=greg ? (-(yy/100) + yy/400 - 32045) : -32083
        new(jd,str)
      end
      def self.from_jd(jd)
        raise ArgumentError,'invalid Julian day' unless jd.is_a?(Integer)
        if jd>=2299161
          a=jd+32044;b=(4*a+3)/146097;c=a-(146097*b)/4
          d=(4*c+3)/1461;e=c-(1461*d)/4;m=(5*e+2)/153
          day=e-(153*m+2)/5+1;month=m+3-12*(m/10);year=100*b+d-4800+m/10
        else
          c=jd+32082;d=(4*c+3)/1461;e=c-(1461*d)/4;m=(5*e+2)/153
          day=e-(153*m+2)/5+1;month=m+3-12*(m/10);year=d-4800+m/10
        end
        raise ArgumentError,'date outside supported ISO range' unless year.between?(0,9999)
        new(jd,sprintf('%04d-%02d-%02d',year,month,day))
      end
      def initialize(jd,iso);@jd=jd;@iso=iso.dup.freeze;freeze;end
      def iso8601;@iso;end
      def <=>(other);other.is_a?(Day) ? (@jd<=>other.jd) : nil;end
      def +(n);raise ArgumentError,'not integral day offset' unless n.is_a?(Integer);self.class.from_jd(@jd+n);end
    end
    # Preserve old optional explicit-path API only for the original verified JSON
    # bytes; no parser or dynamic arbitrary source load is used. Default is in-memory.
    def asset(value,path,expected_sha)
      if path && sha256_hex(File.binread(path))!=expected_sha
        raise ArgumentError,'explicit legacy JSON does not match bundled factual asset'
      end
      value
    end
  end
end

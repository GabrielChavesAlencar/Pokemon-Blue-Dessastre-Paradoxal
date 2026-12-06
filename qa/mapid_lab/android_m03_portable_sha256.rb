# QA-only SHA-256. No optional Ruby extension, process, or network access.
module BlueM03PortableSHA256
  LIMIT = 16 * 1024 * 1024
  MASK = 0xffffffff
  IV = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19].freeze
  K = %w[
    428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5
    d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174
    e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da
    983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967
    27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85
    a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070
    19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3
    748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2
  ].map { |word| word.to_i(16) }.freeze

  def self.rotr(x, s)
    ((x >> s) | (x << (32 - s))) & MASK
  end

  def self.hexdigest(bytes)
    raise ArgumentError, "synthetic SHA-256 input too large" if bytes.bytesize > LIMIT
    n = bytes.bytesize
    message = bytes.b + "\x80".b + ("\x00".b * ((55 - n) % 64)) + [n * 8].pack("Q>")
    h = IV.dup
    (0...message.bytesize).step(64) do |offset|
      w = message.byteslice(offset, 64).unpack("N16")
      (16...64).each do |i|
        x = w[i-15]
        y = w[i-2]
        w[i] = (w[i-16] + (rotr(x,7) ^ rotr(x,18) ^ (x >> 3)) + w[i-7] +
                (rotr(y,17) ^ rotr(y,19) ^ (y >> 10))) & MASK
      end
      a,b,c,d,e,f,g,hh = h
      64.times do |i|
        sum1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25)
        ch = (e & f) ^ ((~e) & g)
        t1 = (hh + sum1 + ch + K[i] + w[i]) & MASK
        sum0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22)
        maj = (a & b) ^ (a & c) ^ (b & c)
        a,b,c,d,e,f,g,hh = (t1 + sum0 + maj) & MASK,a,b,c,(d + t1) & MASK,e,f,g
      end
      [a,b,c,d,e,f,g,hh].each_with_index { |v,i| h[i] = (h[i]+v) & MASK }
    end
    h.map { |x| "%08x" % x }.join
  end

  def self.file_hexdigest(path)
    hexdigest(File.binread(path, LIMIT + 1))
  end
end

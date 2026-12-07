// NPU_UT_0301: reset đưa bộ đếm về 0, mỗi cạnh clock có en thì tăng 1, en = 0 thì giữ nguyên.
module tb;
  logic clk = 0, rst_n = 0, en = 0;
  logic [3:0] count;
  int errors = 0;
  npu_counter #(.W(4)) dut (.clk(clk), .rst_n(rst_n), .en(en), .count(count));
  always #5 clk = ~clk;
  initial begin
    #12 rst_n = 1;
    if (count !== 4'd0) errors++;
    en = 1; repeat (3) @(posedge clk); #1;
    if (count !== 4'd3) errors++;
    en = 0; repeat (2) @(posedge clk); #1;
    if (count !== 4'd3) errors++;
    if (errors == 0) $display("NPU_UT_0301 PASS");
    else $display("NPU_UT_0301 FAIL: %0d check(s) sai", errors);
    $finish;
  end
endmodule
